# Chatbot Usage Guide

## Quick Start

Run the chatbot:
```bash
python main.py
```

## Features

### 1. **Resolve First, File Later Workflow**
The chatbot attempts to resolve issues via knowledge base before creating tickets.

**Example:**
```
You: My laptop is not working
Bot: [KB Answer] Did this help? (Yes/No)
You: No
Bot: I'll help you create a support ticket. What's your name?
```

### 2. **Form Filling Agent**
The chatbot automatically extracts information from your conversation to fill forms.

**Example:**
```
You: My name is John Doe, email john@example.com, I'm having issues with my printer
Bot: [Extracts: name, email, category=hardware, description]
     I've captured your information. What's the priority level?
```

### 3. **Visual Form Status**
After each response, you'll see:
- Filled fields (what the agent has extracted)
- Missing required fields (what's still needed)

## Commands

- `exit` or `quit` - End the session
- `reset` - Start a new conversation

## Example Conversations

### Scenario 1: Problem Statement → KB → Escalation
```
You: My laptop crashed
Bot: [KB provides troubleshooting steps]
     Did this help?
You: No, still not working
Bot: I'll help you create a support ticket. What's your name?
```

### Scenario 2: Question → KB → Resolution
```
You: How do I reset my password?
Bot: [KB provides password reset instructions]
     Did this help?
You: Yes, thanks!
Bot: Great! I'm glad I could help.
```

### Scenario 3: Direct Ticket Creation
```
You: I need to create a ticket for a broken monitor
Bot: I'll help you create a support ticket. What's your name?
You: John Doe
Bot: What's your email?
You: john@example.com
Bot: [Continues collecting required fields]
```

## Required Fields

The chatbot will collect these required fields:
1. **Name** - Your contact name
2. **Email** - Your email address
3. **Category** - Issue category (hardware, software, network, etc.)
4. **Description** - Problem description
5. **Priority** - Priority level (low, medium, high, critical)

## Tips

1. **Be specific** - The more details you provide, the better the agent can extract information
2. **Answer naturally** - You don't need to format your responses in a specific way
3. **Check form status** - After each response, review what fields have been filled
4. **Use KB first** - Try asking questions before creating tickets - the KB might have the answer!

## Troubleshooting

### Error: 'field_extractor'
- **Fixed!** This was a routing issue that has been resolved.

### No response from KB
- The KB might not have information about your query
- The chatbot will offer to create a ticket instead

### Form not filling
- Make sure you're providing information in natural language
- The agent extracts: names, emails, categories, descriptions from your messages

## What Was Fixed

1. ✅ **Routing Error** - Fixed graph routing to properly handle field extraction
2. ✅ **Schema Update** - Updated initial state to use correct schema with name/email as required
3. ✅ **Intent Constants** - Added missing INTENT_PROBLEM_STATEMENT constant
4. ✅ **Form Status Display** - Added visual form status after each response

## Next Steps

Try these test scenarios:
1. "Hi" - Test greeting
2. "My laptop is not working" - Test problem statement → KB
3. "How do I reset my password?" - Test question → KB
4. "I need a ticket for a broken printer" - Test direct ticket creation

Enjoy chatting with your intelligent IT support agent! 🚀

