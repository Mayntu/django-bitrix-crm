from typing import Optional, List

from django.dispatch import Signal

from bitrixapp.models import ListenSignal


class BizProcSignal(Signal):
    """
    Class for signals to start bizproc.
    Required args for signal send: integration_id, entity_type, entity_bx_id
    """

    def __init__(self, name: str, providing_args: Optional[List[str]] = None,
                 use_caching: bool = False) -> None:
        self.name = name
        super().__init__(providing_args, False)


def bizproc_signals_receiver(sender, signal, integration_id: int,
                             entity_type: str, entity_bx_id: int, **kwargs):
    from bitrixapp.tasks import start_bizproc_task

    listen_signals = ListenSignal.objects \
        .filter(integration__id=integration_id, signal_name=signal.name)
    if not listen_signals.exists():
        return
    for listen_signal in listen_signals:
        start_bizproc_task.delay(
            integration_id, listen_signal.bizproc_template_id,
            entity_type, entity_bx_id, **kwargs)
