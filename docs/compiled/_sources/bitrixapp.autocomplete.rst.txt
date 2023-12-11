.. _bitrixapp.autocomplete:


Серверное автодополнение для Select2
====================================

**Содержит поля, утилиты, вьюхи и виджеты для большинства поддерживаемых сущностей Битрикс24.**

Использование без переопределения (фильтрация по умолчанию)
-----------------------------------------------------------

Используем в форме специальное поле и виджет:

.. code-block:: python

    class CustomForm(Form):
        crm_deal = Bitrix24EntityChoiceField(widget=CrmDealWidget())

Подключаем модуль в urls.py:

.. code-block:: python

    urlpatterns = [
        ...
        path('default/', include('bitrixapp.autocomplete.urls')),
        ...
    ]

Использование c переопределением (расширенная фильтрация)
---------------------------------------------------------

Используем в форме специальное поле и виджет:

.. code-block:: python

    class CustomForm(Form):
        crm_deal = Bitrix24EntityChoiceField(widget=CrmDealWidget())

Делаем вьюху с расширенной фильтрацией

.. code-block:: python

    class CustomCrmDealAutocompleteView(CrmDealAutocompleteView):

        def initialize(self, request, *args, **kwargs) -> Optional[HttpResponse]:
            response = super().initialize(request, *args, **kwargs)
            if response is None:
                self.queryset = get_deals_qs(request)
            return response

Подключаем модуль и вьюху в urls.py:

.. code-block:: python

    urlpatterns = [
        ...
        path('default/', include('bitrixapp.autocomplete.urls')),
        path('select2/crm-deal/',
             CustomCrmDealAutocompleteView.as_view(),
             name='crm-deal-select2'),
        ...
    ]

``name`` используется для получения адреса в виджете, поэтому оно должно
совпадать с тем, которое используется в ``bitrixapp.autocomplete.urls``
для оригинальной вьюхи (``reverse`` обработает тот, который находится ниже).

При этом адрес обязательно должен отличаться от оригинала (в данном примере
у него отсутствует префикс ``default/``), иначе оригинальная вьюха перехватит
управление, т.к. при запросе выбирается первый подходящий ``path``.

Элементы
--------

Поля
^^^^

.. autoclass:: bitrixapp.autocomplete.fields.Bitrix24EntityChoiceField
.. autoclass:: bitrixapp.autocomplete.fields.Bitrix24EntityMultipleChoiceField

Виджеты
^^^^^^^

См. ``bitrixapp.autocomplete.widgets``, сюда нет смысла выводить.

Утилиты
^^^^^^^

.. autoclass:: bitrixapp.autocomplete.utils.label_from_instance

Вьюхи
^^^^^

См. ``bitrixapp.autocomplete.views``, все они построены на базе
``AutocompleteMixin``.

.. autoclass:: bitrixapp.autocomplete.views.AutocompleteMixin
    :members:
    :undoc-members:

