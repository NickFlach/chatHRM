import json
import logging
import os
from typing import List, Dict, Tuple
from datetime import datetime
from app import db
from models import LearningExample, ModelState

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import Dataset, DataLoader
    import numpy as np
    from hrm_model import HierarchicalReasoningModel
    HAS_TORCH = True
except ImportError:
    from hrm_model_simple import SimpleHierarchicalReasoningModel as HierarchicalReasoningModel
    HAS_TORCH = False
    logging.warning("PyTorch not available. Using simplified training implementation.")

class ConversationDataset(Dataset):
    """Dataset for conversation training data"""
    
    def __init__(self, examples: List[Dict], tokenizer, max_length: int = 512):
        self.examples = examples
        self.tokenizer = tokenizer
        self.max_length = max_length
        
    def __len__(self):
        return len(self.examples)
    
    def __getitem__(self, idx):
        example = self.examples[idx]
        
        # Prepare input and target
        input_text = f"<human> {example['input_text']} <bot>"
        target_text = example['target_response']
        
        # Tokenize
        input_ids = self.tokenizer.encode(input_text, return_tensors='pt').squeeze()
        target_ids = self.tokenizer.encode(target_text, return_tensors='pt').squeeze()
        
        # Truncate if necessary
        if len(input_ids) > self.max_length:
            input_ids = input_ids[:self.max_length]
        if len(target_ids) > self.max_length:
            target_ids = target_ids[:self.max_length]
        
        # Pad to max length
        input_padded = torch.zeros(self.max_length, dtype=torch.long)
        target_padded = torch.zeros(self.max_length, dtype=torch.long)
        
        input_padded[:len(input_ids)] = input_ids
        target_padded[:len(target_ids)] = target_ids
        
        # Create attention mask
        attention_mask = torch.zeros(self.max_length)
        attention_mask[:len(input_ids)] = 1
        
        return {
            'input_ids': input_padded,
            'attention_mask': attention_mask,
            'target_ids': target_padded,
            'quality_score': torch.tensor(example['quality_score'], dtype=torch.float)
        }

class HRMTrainer:
    """Trainer for the HRM model with learning from user feedback"""
    
    def __init__(self, model: HierarchicalReasoningModel, tokenizer):
        self.model = model
        self.tokenizer = tokenizer
        self.device = torch.device('cpu')  # CPU-optimized
        
        # Training configuration
        self.learning_rate = 1e-4
        self.batch_size = 4  # Small batch size for CPU
        self.max_epochs = 10
        self.min_examples = 10
        
        # Initialize optimizer
        self.optimizer = optim.AdamW(
            self.model.parameters(),
            lr=self.learning_rate,
            weight_decay=1e-5
        )
        
        # Loss functions
        self.criterion = nn.CrossEntropyLoss(ignore_index=0)  # Ignore padding
        
    def get_training_data(self, min_quality: float = 0.3) -> List[Dict]:
        """Get training examples from database"""
        try:
            examples = LearningExample.query\
                .filter(LearningExample.quality_score >= min_quality)\
                .filter(LearningExample.used_for_training == False)\
                .all()
            
            return [example.to_dict() for example in examples]
            
        except Exception as e:
            logging.error(f"Error getting training data: {e}")
            return []
    
    def prepare_basic_training_data(self) -> List[Dict]:
        """Prepare basic conversation patterns for initial training"""
        basic_patterns = [
            {
                'input_text': 'hello',
                'target_response': 'Hello! How can I help you today?',
                'quality_score': 1.0
            },
            {
                'input_text': 'hi',
                'target_response': 'Hi there! What would you like to talk about?',
                'quality_score': 1.0
            },
            {
                'input_text': 'how are you',
                'target_response': 'I\'m doing well, thank you for asking! How are you?',
                'quality_score': 1.0
            },
            {
                'input_text': 'what is your name',
                'target_response': 'I\'m an AI assistant powered by the Hierarchical Reasoning Model.',
                'quality_score': 1.0
            },
            {
                'input_text': 'tell me about yourself',
                'target_response': 'I\'m an AI chatbot using Hierarchical Reasoning Model architecture. I have about 27 million parameters and I\'m designed to learn from our conversations.',
                'quality_score': 1.0
            },
            {
                'input_text': 'what can you do',
                'target_response': 'I can have conversations, answer questions, and help with various topics. I\'m constantly learning from interactions to improve my responses.',
                'quality_score': 1.0
            },
            {
                'input_text': 'bye',
                'target_response': 'Goodbye! Feel free to come back anytime for another chat.',
                'quality_score': 1.0
            },
            {
                'input_text': 'thank you',
                'target_response': 'You\'re welcome! I\'m happy to help.',
                'quality_score': 1.0
            },
            {
                'input_text': 'explain something',
                'target_response': 'I\'d be happy to explain something for you. What topic would you like me to explain?',
                'quality_score': 1.0
            },
            {
                'input_text': 'help me',
                'target_response': 'Of course! I\'m here to help. What do you need assistance with?',
                'quality_score': 1.0
            }
        ]
        
        return basic_patterns
    
    def train_model(self, use_basic_data: bool = True) -> Dict[str, float]:
        """
        Train the HRM model on available data
        
        Args:
            use_basic_data: Whether to include basic conversation patterns
            
        Returns:
            Dictionary containing training metrics
        """
        logging.info("Starting HRM model training...")
        
        # Get training data
        training_examples = self.get_training_data()
        
        if use_basic_data:
            basic_examples = self.prepare_basic_training_data()
            training_examples.extend(basic_examples)
        
        if len(training_examples) < self.min_examples:
            logging.warning(f"Not enough training examples: {len(training_examples)}")
            return {'error': 'Insufficient training data'}
        
        logging.info(f"Training with {len(training_examples)} examples")
        
        # Create dataset and dataloader
        dataset = ConversationDataset(training_examples, self.tokenizer)
        dataloader = DataLoader(
            dataset, 
            batch_size=self.batch_size, 
            shuffle=True,
            drop_last=True
        )
        
        # Training loop
        self.model.train()
        total_loss = 0
        num_batches = 0
        
        for epoch in range(self.max_epochs):
            epoch_loss = 0
            
            for batch_idx, batch in enumerate(dataloader):
                # Move to device
                input_ids = batch['input_ids'].to(self.device)
                attention_mask = batch['attention_mask'].to(self.device)
                target_ids = batch['target_ids'].to(self.device)
                quality_scores = batch['quality_score'].to(self.device)
                
                # Zero gradients
                self.optimizer.zero_grad()
                
                # Forward pass
                outputs = self.model(input_ids, attention_mask)
                logits = outputs['logits']
                
                # Calculate loss with quality weighting
                loss = self.calculate_weighted_loss(logits, target_ids, quality_scores)
                
                # Backward pass using one-step gradient approximation
                try:
                    # Use the model's one-step gradient approximation
                    self.model.one_step_gradient_approximation(loss)
                    
                    # Clip gradients
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    
                    # Update parameters
                    self.optimizer.step()
                    
                except Exception as e:
                    logging.warning(f"Using standard backpropagation due to error: {e}")
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    self.optimizer.step()
                
                epoch_loss += loss.item()
                
                if batch_idx % 10 == 0:
                    logging.info(f"Epoch {epoch+1}/{self.max_epochs}, Batch {batch_idx}, Loss: {loss.item():.4f}")
            
            avg_epoch_loss = epoch_loss / len(dataloader)
            total_loss += avg_epoch_loss
            num_batches += 1
            
            logging.info(f"Epoch {epoch+1} completed. Average Loss: {avg_epoch_loss:.4f}")
        
        # Mark examples as used
        example_ids = [ex['id'] for ex in training_examples if 'id' in ex]
        if example_ids:
            self.mark_examples_used(example_ids)
        
        # Save model state
        self.save_model_state(len(training_examples), total_loss / max(num_batches, 1))
        
        logging.info("Training completed successfully")
        
        return {
            'total_examples': len(training_examples),
            'epochs': self.max_epochs,
            'avg_loss': total_loss / max(num_batches, 1),
            'final_loss': epoch_loss / len(dataloader)
        }
    
    def calculate_weighted_loss(self, logits: torch.Tensor, targets: torch.Tensor, 
                              quality_scores: torch.Tensor) -> torch.Tensor:
        """Calculate loss weighted by quality scores"""
        batch_size, seq_len, vocab_size = logits.shape
        
        # Reshape for loss calculation
        logits_flat = logits.view(-1, vocab_size)
        targets_flat = targets.view(-1)
        
        # Calculate per-token loss
        token_losses = self.criterion(logits_flat, targets_flat)
        
        # Weight by quality scores (expand to match sequence length)
        weights = quality_scores.unsqueeze(1).expand(-1, seq_len).reshape(-1)
        
        # Apply weights and average
        weighted_loss = (token_losses * weights).mean()
        
        return weighted_loss
    
    def mark_examples_used(self, example_ids: List[int]):
        """Mark training examples as used"""
        try:
            LearningExample.query.filter(LearningExample.id.in_(example_ids))\
                .update({'used_for_training': True}, synchronize_session=False)
            db.session.commit()
            logging.info(f"Marked {len(example_ids)} examples as used")
        except Exception as e:
            logging.error(f"Error marking examples as used: {e}")
            db.session.rollback()
    
    def save_model_state(self, training_samples: int, avg_loss: float):
        """Save current model state to database"""
        try:
            # Generate version name
            version = f"hrm-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            
            # Save model parameters
            model_path = f"models/{version}.pth"
            os.makedirs("models", exist_ok=True)
            
            torch.save({
                'model_state_dict': self.model.state_dict(),
                'model_config': {
                    'vocab_size': self.model.vocab_size,
                    'embed_dim': self.model.embed_dim,
                    'hidden_dim': self.model.hidden_dim,
                    'num_high_cycles': self.model.num_high_cycles,
                    'num_low_steps': self.model.num_low_steps,
                    'max_seq_length': self.model.max_seq_length
                },
                'training_info': {
                    'training_samples': training_samples,
                    'avg_loss': avg_loss,
                    'timestamp': datetime.now().isoformat()
                }
            }, model_path)
            
            # Update database
            model_state = ModelState(
                model_version=version,
                parameters_path=model_path,
                training_samples=training_samples,
                performance_metrics=json.dumps({
                    'avg_loss': avg_loss,
                    'training_date': datetime.now().isoformat()
                }),
                is_active=True
            )
            
            # Set previous models as inactive
            ModelState.query.update({'is_active': False})
            
            db.session.add(model_state)
            db.session.commit()
            
            logging.info(f"Saved model state: {version}")
            
        except Exception as e:
            logging.error(f"Error saving model state: {e}")
            db.session.rollback()
    
    def evaluate_model(self, test_examples: List[Dict]) -> Dict[str, float]:
        """Evaluate model performance on test examples"""
        if not test_examples:
            return {'error': 'No test examples provided'}
        
        self.model.eval()
        total_loss = 0
        correct_predictions = 0
        total_predictions = 0
        
        with torch.no_grad():
            for example in test_examples:
                try:
                    input_text = f"<human> {example['input_text']} <bot>"
                    target_text = example['target_response']
                    
                    # Tokenize
                    input_ids = self.tokenizer.encode(input_text, return_tensors='pt')
                    
                    # Generate response
                    generated = self.model.generate(
                        input_ids,
                        max_new_tokens=50,
                        temperature=0.1,
                        do_sample=False
                    )
                    
                    # Decode and compare (simplified evaluation)
                    generated_text = self.tokenizer.decode(
                        generated[0][input_ids.shape[1]:], 
                        skip_special_tokens=True
                    )
                    
                    # Simple similarity check (could be improved)
                    similarity = self.calculate_similarity(generated_text, target_text)
                    if similarity > 0.5:
                        correct_predictions += 1
                    
                    total_predictions += 1
                    
                except Exception as e:
                    logging.error(f"Error evaluating example: {e}")
                    continue
        
        accuracy = correct_predictions / max(total_predictions, 1)
        
        return {
            'accuracy': accuracy,
            'correct_predictions': correct_predictions,
            'total_predictions': total_predictions,
            'avg_loss': total_loss / max(total_predictions, 1)
        }
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Simple similarity calculation between two texts"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 and not words2:
            return 1.0
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)

def schedule_training():
    """Schedule periodic model training based on new data"""
    from conversation_manager import ConversationManager
    
    conversation_manager = ConversationManager()
    
    # Check if there are enough new learning examples
    new_examples = conversation_manager.get_learning_examples(min_quality=0.5, limit=50)
    
    if len(new_examples) >= 10:  # Minimum threshold
        logging.info(f"Found {len(new_examples)} new examples. Starting training...")
        
        # Initialize trainer (would need to get model and tokenizer from somewhere)
        # This is a simplified version - in practice, you'd load the current model
        
        try:
            # Training would happen here
            logging.info("Training scheduled successfully")
            return True
        except Exception as e:
            logging.error(f"Error in scheduled training: {e}")
            return False
    else:
        logging.info(f"Not enough new examples for training: {len(new_examples)}")
        return False
