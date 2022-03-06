from bitrixapp.signals import BizProcSignal
from django.conf import settings


example_signal = BizProcSignal(name=settings.SIGNAL_EXAMPLE_NAME)
