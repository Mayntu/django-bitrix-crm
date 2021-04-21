from django.conf import settings

# webhook: handler_path
# if handler is None webhook will not be registered
# webhooks must take api, integration, and webhook_data as arguments
WEBHOOKS = {
    'onCrmCompanyAdd': 'bitrixapp.services.webhook_company_create_update',
    'onCrmCompanyUpdate': 'bitrixapp.services.webhook_company_create_update',
    'onCrmContactAdd': 'bitrixapp.services.webhook_contact_create_update',
    'onCrmContactUpdate': 'bitrixapp.services.webhook_contact_create_update',
    'onCrmDealAdd': 'bitrixapp.services.webhook_deal_create_update',
    'onCrmDealUpdate': 'bitrixapp.services.webhook_deal_create_update',
}
WEBHOOKS.update(getattr(settings, 'WEBHOOKS', {}))
