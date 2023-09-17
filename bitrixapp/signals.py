from typing import Any

from django.dispatch import Signal


class BizProcSignal(Signal):
    """
    Расширенная версия ``Signal``, отличается явным указанием имени сигнала.
    Сигналы создаются и вызываются аналогично джанговским, но используются для
    запуска бизнес-процессов.
    """
    def __init__(self, name: str, use_caching: bool = False) -> None:
        self.name = name
        super().__init__(use_caching=use_caching)


def bizproc_signals_receiver(sender: Any, signal: BizProcSignal,
                             integration_id: int, entity_type: str,
                             entity_bx_id: int, **kwargs) -> None:
    """
    Автоматически регистрируется в качестве получателя всех BizProcSignal,
    указанных в ``BITRIXAPP_CONFIG.signals``. При наличии подписки на сигнал
    (объект модели ``ListenSignal``) запускает шаблон бизнес-процесса для
    сущности Битрикс24, параметры которой были переданы при отправке сигнала.

    >>> mysignal = BizProcSignal(name='mysignal')
    >>> mysignal.send(None, integration_id=1, entity_type='crm_deal', entity_bx_id=1)
    """
    from bitrixapp.models import ListenSignal
    from bitrixapp.tasks import start_bizproc_task

    listen_signals = ListenSignal.objects \
        .filter(integration__id=integration_id, signal_name=signal.name)

    for listen_signal in listen_signals:
        start_bizproc_task.delay(
            integration_id, listen_signal.bizproc_template_id,
            entity_type, entity_bx_id, **kwargs)
