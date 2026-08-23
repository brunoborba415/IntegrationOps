'''Default monitored integration catalog and response contracts.'''

from dataclasses import dataclass

from app.core.config import settings


@dataclass(frozen=True, slots=True)
class IntegrationSpec:
    '''Configuration required to register and validate an integration.'''

    name: str
    base_url: str
    endpoint: str
    required_fields: frozenset[str]


def get_default_integration_specs() -> tuple[IntegrationSpec, ...]:
    '''Build default definitions from environment-based configuration.'''
    base_url = settings.simulator_base_url.rstrip('/')
    return (
        IntegrationSpec(
            name='Order API',
            base_url=base_url,
            endpoint='/orders/ORD-1001',
            required_fields=frozenset(
                {'order_id', 'status', 'customer_reference', 'item_count'},
            ),
        ),
        IntegrationSpec(
            name='Inventory API',
            base_url=base_url,
            endpoint='/inventory/SKU-100234',
            required_fields=frozenset(
                {
                    'sku',
                    'available_quantity',
                    'reserved_quantity',
                    'warehouse',
                },
            ),
        ),
        IntegrationSpec(
            name='Billing API',
            base_url=base_url,
            endpoint='/billing/invoices/INV-1001',
            required_fields=frozenset(
                {'invoice_id', 'status', 'amount', 'currency'},
            ),
        ),
    )


def required_fields_by_name() -> dict[str, frozenset[str]]:
    '''Return expected response fields keyed by persisted integration name.'''
    return {
        integration.name: integration.required_fields
        for integration in get_default_integration_specs()
    }

