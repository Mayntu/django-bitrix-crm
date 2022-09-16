from typing import Optional, Tuple, Any

import requests

from bitrixapp.choices import SMSProviders
from bitrixapp.utils import report


class SMSBackend:
    Providers = SMSProviders

    smsc: Optional['smsc_api.SMSC'] = None
    smsru: Optional[dict] = None

    def __init__(self, provider: str, config: dict) -> None:
        self.provider = provider
        if provider == self.Providers.SMSC:
            import smsc_api
            self.smsc = smsc_api.SMSC(**config)
        elif provider == self.Providers.SMSRU:
            self.smsru = config.copy()
        else:
            raise NotImplementedError()

    def send(self, phone: str, message: str) -> bool:
        success, response = self._send(phone, message)
        if not success:
            report('Ошибка отправки SMS', extra={
                'provider': self.provider,
                'smsc': self.smsc,
                'smsru': self.smsru,
                'response': response,
            })
        return success

    def _send(self, phone: str, message: str) -> Tuple[bool, Any]:
        if self.provider == self.Providers.SMSC:
            response = self.smsc.send_sms(phone, message)
            return int(response[1]) > 0, response
        elif self.provider == self.Providers.SMSRU:
            phone = phone.strip('+')
            url = f'https://sms.ru/sms/send'
            response = requests.get(
                url,
                params={
                    'api_id': self.smsru['api_id'],
                    'json': 1,
                    'from': self.smsru['from'],
                    'to': phone,
                    'msg': message,
                })

            if response.status_code > 200:
                return False, response

            rj = response.json()
            success_codes = [100, 101, 102, 103]

            if rj['status_code'] not in success_codes:
                return False, response

            return rj['sms'][phone]['status_code'] in success_codes, response
        else:
            raise NotImplementedError()


def get_sms_connection(integration_settings: 'IntegrationSettings'
                       ) -> Optional[SMSBackend]:
    if integration_settings.sms_support:
        provider = integration_settings.sms_support_provider
        if provider == SMSProviders.SMSC:
            config = integration_settings.sms_support_smsc_config
            return SMSBackend(provider, config)
        elif provider == SMSProviders.SMSRU:
            config = integration_settings.sms_support_smsru_config
            return SMSBackend(provider, config)
    return None
