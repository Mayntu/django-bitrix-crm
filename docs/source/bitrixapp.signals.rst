.. _bitrixapp.signals:


Сигналы для запуска бизнес-процессов
====================================

Построены на основе джанговских сигналов. Сначала создаётся и отправляется
сигнал:

.. code-block:: python

    mysignal = BizProcSignal(name='mysignal')
    mysignal.send(None, integration_id=1, entity_type='crm_deal', entity_bx_id=1)

Затем запускается обработчик
:py:func:`bitrixapp.signals.bizproc_signals_receiver`, который проверяет
наличие подписки на данный сигнал для данной интеграции и отстреливает Celery
задачу :py:func:`bitrixapp.tasks.start_bizproc_task`, которая и запускает
нужный бизнес-процесс.

.. autoclass:: bitrixapp.signals.BizProcSignal

.. autofunction:: bitrixapp.signals.bizproc_signals_receiver

.. autofunction:: bitrixapp.tasks.start_bizproc_task

Для управления подписками на сигналы используется модель
:py:class:`bitrixapp.models.ListenSignal` и группа вьюх ``ListenSignal*View``.

.. autoclass:: bitrixapp.models.ListenSignal

.. autoclass:: bitrixapp.views.signal.ListenSignalCreateView
.. autoclass:: bitrixapp.views.signal.ListenSignalUpdateView
.. autoclass:: bitrixapp.views.signal.ListenSignalDeleteView
.. autoclass:: bitrixapp.views.signal.ListenSignalListView
