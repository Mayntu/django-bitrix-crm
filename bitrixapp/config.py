from django.conf import settings

# webhook: handler_path
# if handler is None webhook will not be registered
# webhooks must take api, integration, and webhook_data as arguments
WEBHOOKS = {
    'onCrmDealAdd': 'bitrixapp.services.webhook_deal_create_update',
    'onCrmDealUpdate': 'bitrixapp.services.webhook_deal_create_update',
}
WEBHOOKS.update(getattr(settings, 'WEBHOOKS', {}))
