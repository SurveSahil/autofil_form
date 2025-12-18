# External System Adapters

This directory contains adapters for external systems and services.

## Planned Contents (Future Phases)

- **Ticket system adapter**: Interface to ticketing system for submission
- **Email validator**: External email validation service integration
- **Phone number validator**: Phone format validation service
- **Session storage adapter**: Interface to session persistence layer
- **Analytics adapter**: Interface to telemetry/analytics system

## Adapter Pattern

All adapters must follow these principles:

### Interface-Based Design
Each adapter provides a clear interface that abstracts implementation details.

### Error Handling
Adapters must handle external system failures gracefully:
- Network timeouts
- Service unavailability
- Invalid responses
- Rate limiting

### Dependency Injection
Adapters should be injected into nodes, not imported directly, to enable:
- Testing with mock adapters
- Environment-specific implementations
- Runtime adapter swapping

### State Independence
Adapters do NOT maintain state. They receive input, call external system, return output.

## Example Adapter Structure

```python
# adapters/ticket_system.py
class TicketSystemAdapter:
    def submit_ticket(self, payload: dict) -> dict:
        """
        Submits ticket to external system.
        
        Args:
            payload: Form data to submit
            
        Returns:
            Ticket ID and confirmation details
            
        Raises:
            SubmissionError: If submission fails
        """
        pass
```

## Current Status

**Phase 2**: Placeholder directory only
**Phase 9+**: Adapters will be implemented when submission logic is developed
