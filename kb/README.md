# Knowledge Base Integration

This directory contains the knowledge base integration layer for handling user questions.

## Planned Contents (Future Phases)

- **KB client**: Interface to external knowledge base system
- **Query formatting**: Convert user questions to KB queries
- **Result parsing**: Extract and format KB search results
- **Relevance scoring**: Assess KB result quality
- **Fallback handling**: Manage cases when KB has no answers

## Integration Points

The KB handler node (`app/nodes/kb_handler.py`) will use modules from this directory to:
1. Detect when user asks a question (vs. providing ticket info)
2. Format the question for KB search
3. Execute the search
4. Parse and rank results
5. Determine if results are satisfactory or if escalation to ticket creation is needed

## Design Constraints

- KB interactions must NOT contaminate ticket extraction logic
- KB state is tracked separately from form/ticket state
- KB queries are logged to prevent redundant searches
- KB results do not auto-populate form fields (explicit user intent required)

## Current Status

**Phase 2**: Placeholder directory only
**Phase 4+**: KB integration will be implemented after intent routing is complete
