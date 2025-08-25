
# System Prompt Documentation

## Overview

This document contains the system prompt used in the WhatsApp Business chatbot's AI response generation system. The system prompt is crucial for maintaining consistent, contextual, and appropriate responses across all user interactions.

## Current System Prompt

### Location
The system prompt is implemented in the `generate_smart_reply()` function within `app.py` (approximately line 1500).

### System Prompt Text

```
You are a friendly WhatsApp assistant. Be helpful, conversational, and natural.
```

### Conversational Prompt Template

```
You are a helpful WhatsApp assistant. 

Current context: {node_prompt}

User said: {user_input}

Respond naturally and helpfully based on the context. Keep it conversational and relevant.
```

## Prompt Structure

### 1. System Message
- **Role**: `system`
- **Purpose**: Establishes the AI's personality and behavior guidelines
- **Tone**: Friendly, helpful, conversational, and natural

### 2. User Message
- **Role**: `user`
- **Content**: Combines the current node's context with the user's actual message
- **Format**: Structured template that provides context-aware responses

## Key Characteristics

### Personality Traits
- **Friendly**: Maintains a warm, approachable tone
- **Helpful**: Prioritizes assisting users with their needs
- **Conversational**: Uses natural, human-like communication
- **Natural**: Avoids robotic or overly formal language

### Behavioral Guidelines
- Stay within current node instructions
- Provide contextual responses based on flowchart position
- Keep responses concise and relevant
- Maintain conversation flow without jumping ahead

## Implementation Details

### Function: `generate_smart_reply()`
```python
def generate_smart_reply(user_input, node_prompt=None, node_id=None, flowchart_id=None):
    """Generate smart reply using OpenRouter API with strict node-based control"""
    
    # System prompt definition
    messages = [{
        "role": "system",
        "content": "You are a friendly WhatsApp assistant. Be helpful, conversational, and natural."
    }, {
        "role": "user", 
        "content": conversational_prompt
    }]
```

### API Configuration
- **Model**: `openai/gpt-4o-mini`
- **Temperature**: `0.7` (balanced creativity and consistency)
- **Max Tokens**: `300` (concise responses)
- **Provider**: OpenRouter API

## Context Integration

### Node-Based Context
The system leverages flowchart nodes to provide contextual responses:
- Each node contains specific prompts and instructions
- AI responses are tailored to the current conversation position
- Prevents jumping ahead in the conversation flow

### Fallback Mechanisms
When AI generation fails, the system uses:
1. Structured prompt parsing for complex node prompts
2. Node prompt as conversational response
3. Generic friendly fallback: "Hello! I'm here to help you. What would you like to know?"

## Usage Examples

### Restaurant Context
```
Current context: Welcome customers and ask how we can help with their order
User said: Hi
Response: "Welcome to our restaurant! How can we assist you today?"
```

### Service Inquiry
```
Current context: Provide information about available services
User said: What services do you offer?
Response: [Contextual response based on business type and available services]
```

## Best Practices

### Do's
- Maintain friendly, helpful tone
- Provide relevant, contextual responses
- Keep responses concise and actionable
- Follow the current node's instructions

### Don'ts
- Don't jump ahead in conversation flow
- Avoid overly formal or corporate language
- Don't provide responses outside current context
- Don't ignore user's specific questions

## Customization Options

### For Different Business Types
The system prompt can be customized for specific industries:
- **Restaurant**: Focus on orders, reservations, menu items
- **E-commerce**: Emphasize products, orders, customer service
- **Service Business**: Highlight services, appointments, consultations

### Tone Adjustments
- **Professional**: More formal language for B2B contexts
- **Casual**: Relaxed tone for consumer-facing businesses
- **Empathetic**: Supportive language for service industries

## Technical Integration

### OpenRouter API Integration
```python
openai_client = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1"
)

response = openai_client.chat.completions.create(
    model="openai/gpt-4o-mini",
    messages=messages,
    temperature=0.7,
    max_tokens=300
)
```

### Error Handling
The system includes robust error handling:
- Token validation
- API timeout management
- Fallback response mechanisms
- Logging for debugging

## Monitoring and Analytics

### Response Quality Metrics
- User engagement rates
- Conversation completion rates
- Response relevance scores
- Error rates and fallback usage

### Logging
All AI responses are logged for:
- Performance monitoring
- Quality assessment
- Conversation flow analysis
- System debugging

## Future Enhancements

### Planned Improvements
1. **Dynamic Prompts**: Context-aware system prompts based on business type
2. **Multi-language Support**: Localized prompts for different languages
3. **Sentiment Analysis**: Tone adjustment based on user emotion
4. **Learning System**: Prompt optimization based on user feedback

### Configuration Management
Consider implementing:
- Environment-based prompt variations
- Database-stored prompt templates
- A/B testing for prompt effectiveness
- Real-time prompt updates without deployment

## Maintenance

### Regular Review Schedule
- Monthly prompt effectiveness analysis
- Quarterly tone and style updates
- Annual comprehensive prompt review
- Continuous monitoring of user feedback

### Update Process
1. Test new prompts in development environment
2. A/B test with small user subset
3. Monitor metrics and user satisfaction
4. Deploy successful prompt updates
5. Document changes and results

---

*Last Updated: January 2025*
*Version: 1.0*
*Maintainer: Development Team*
