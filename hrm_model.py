# Redirect to simplified implementation for compatibility
from hrm_model_simple import (
    SimpleTokenizer,
    SimpleHRMModule,
    SimpleHierarchicalReasoningModel,
    HRMChatbot
)

# Alias for backward compatibility
HierarchicalReasoningModel = SimpleHierarchicalReasoningModel