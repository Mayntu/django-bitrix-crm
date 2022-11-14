from dal_select2.widgets import ModelSelect2, ModelSelect2Multiple


class BitrixUserMixin:

    def __init__(self, url='bitrix-user-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class BitrixUserWidget(BitrixUserMixin, ModelSelect2):
    pass


class BitrixUserMultipleWidget(BitrixUserMixin, ModelSelect2Multiple):
    pass


class CrmActivityMixin:

    def __init__(self, url='crm-activity-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmActivityWidget(CrmActivityMixin, ModelSelect2):
    pass


class CrmActivityMultipleWidget(CrmActivityMixin, ModelSelect2Multiple):
    pass


class CrmCategoryMixin:

    def __init__(self, url='crm-category-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmCategoryWidget(CrmCategoryMixin, ModelSelect2):
    pass


class CrmCategoryMultipleWidget(CrmCategoryMixin, ModelSelect2Multiple):
    pass


class CrmCompanyMixin:

    def __init__(self, url='crm-company-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmCompanyWidget(CrmCompanyMixin, ModelSelect2):
    pass


class CrmCompanyMultipleWidget(CrmCompanyMixin, ModelSelect2Multiple):
    pass


class CrmCompanyUserFieldMixin:

    def __init__(self, url='crm-company-user-field-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmCompanyUserFieldWidget(CrmCompanyUserFieldMixin, ModelSelect2):
    pass


class CrmCompanyUserFieldMultipleWidget(CrmCompanyUserFieldMixin,
                                        ModelSelect2Multiple):
    pass


class CrmContactMixin:

    def __init__(self, url='crm-contact-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmContactWidget(CrmContactMixin, ModelSelect2):
    pass


class CrmContactMultipleWidget(CrmContactMixin, ModelSelect2Multiple):
    pass


class CrmContactUserFieldMixin:

    def __init__(self, url='crm-contact-user-field-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmContactUserFieldWidget(CrmContactUserFieldMixin, ModelSelect2):
    pass


class CrmContactUserFieldMultipleWidget(CrmContactUserFieldMixin,
                                        ModelSelect2Multiple):
    pass


class CrmCurrencyMixin:

    def __init__(self, url='crm-currency-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmCurrencyWidget(CrmCurrencyMixin, ModelSelect2):
    pass


class CrmCurrencyMultipleWidget(CrmCurrencyMixin, ModelSelect2Multiple):
    pass


class CrmDealMixin:

    def __init__(self, url='crm-deal-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmDealWidget(CrmDealMixin, ModelSelect2):
    pass


class CrmDealMultipleWidget(CrmDealMixin, ModelSelect2Multiple):
    pass


class CrmDealUserFieldMixin:

    def __init__(self, url='crm-deal-user-field-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmDealUserFieldWidget(CrmDealUserFieldMixin, ModelSelect2):
    pass


class CrmDealUserFieldMultipleWidget(CrmDealUserFieldMixin,
                                     ModelSelect2Multiple):
    pass


class CrmDealCategoryMixin:

    def __init__(self, url='crm-deal-category-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmDealCategoryWidget(CrmDealCategoryMixin, ModelSelect2):
    pass


class CrmDealCategoryMultipleWidget(CrmDealCategoryMixin,
                                    ModelSelect2Multiple):
    pass


class CrmDealProductRowMixin:

    def __init__(self, url='crm-deal-product-row-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmDealProductRowWidget(CrmDealProductRowMixin, ModelSelect2):
    pass


class CrmDealProductRowMultipleWidget(CrmDealProductRowMixin,
                                      ModelSelect2Multiple):
    pass


class CrmItemMixin:

    def __init__(self, url='crm-item-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmItemWidget(CrmItemMixin, ModelSelect2):
    pass


class CrmItemMultipleWidget(CrmItemMixin, ModelSelect2Multiple):
    pass


class CrmItemFieldMixin:

    def __init__(self, url='crm-item-field-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmItemFieldWidget(CrmItemFieldMixin, ModelSelect2):
    pass


class CrmItemFieldMultipleWidget(CrmItemFieldMixin, ModelSelect2Multiple):
    pass


class CrmItemProductRowMixin:

    def __init__(self, url='crm-item-product-row-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmItemProductRowWidget(CrmItemProductRowMixin, ModelSelect2):
    pass


class CrmItemProductRowMultipleWidget(CrmItemProductRowMixin,
                                      ModelSelect2Multiple):
    pass


class CrmLeadMixin:

    def __init__(self, url='crm-lead-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmLeadWidget(CrmLeadMixin, ModelSelect2):
    pass


class CrmLeadMultipleWidget(CrmLeadMixin, ModelSelect2Multiple):
    pass


class CrmLeadUserFieldMixin:

    def __init__(self, url='crm-lead-user-field-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmLeadUserFieldWidget(CrmLeadUserFieldMixin, ModelSelect2):
    pass


class CrmLeadUserFieldMultipleWidget(CrmLeadUserFieldMixin,
                                     ModelSelect2Multiple):
    pass


class CrmMeasureMixin:

    def __init__(self, url='crm-measure-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmMeasureWidget(CrmMeasureMixin, ModelSelect2):
    pass


class CrmMeasureMultipleWidget(CrmMeasureMixin, ModelSelect2Multiple):
    pass


class CrmProductMixin:

    def __init__(self, url='crm-product-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmProductWidget(CrmProductMixin, ModelSelect2):
    pass


class CrmProductMultipleWidget(CrmProductMixin, ModelSelect2Multiple):
    pass


class CrmQuoteMixin:

    def __init__(self, url='crm-quote-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmQuoteWidget(CrmQuoteMixin, ModelSelect2):
    pass


class CrmQuoteMultipleWidget(CrmQuoteMixin, ModelSelect2Multiple):
    pass


class CrmQuoteUserFieldMixin:

    def __init__(self, url='crm-quote-user-field-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmQuoteUserFieldWidget(CrmQuoteUserFieldMixin, ModelSelect2):
    pass


class CrmQuoteUserFieldMultipleWidget(CrmQuoteUserFieldMixin,
                                      ModelSelect2Multiple):
    pass


class CrmRequisiteMixin:

    def __init__(self, url='crm-requisite-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmRequisiteWidget(CrmRequisiteMixin, ModelSelect2):
    pass


class CrmRequisiteMultipleWidget(CrmRequisiteMixin, ModelSelect2Multiple):
    pass


class CrmSmartInvoiceMixin:

    def __init__(self, url='crm-smart-invoice-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmSmartInvoiceWidget(CrmSmartInvoiceMixin, ModelSelect2):
    pass


class CrmSmartInvoiceMultipleWidget(CrmSmartInvoiceMixin,
                                    ModelSelect2Multiple):
    pass


class CrmStatusMixin:

    def __init__(self, url='crm-status-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmStatusWidget(CrmStatusMixin, ModelSelect2):
    pass


class CrmStatusMultipleWidget(CrmStatusMixin, ModelSelect2Multiple):
    pass


class CrmTypeMixin:

    def __init__(self, url='crm-type-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class CrmTypeWidget(CrmTypeMixin, ModelSelect2):
    pass


class CrmTypeMultipleWidget(CrmTypeMixin, ModelSelect2Multiple):
    pass


class DepartmentMixin:

    def __init__(self, url='department-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class DepartmentWidget(DepartmentMixin, ModelSelect2):
    pass


class DepartmentMultipleWidget(DepartmentMixin, ModelSelect2Multiple):
    pass


class TaskMixin:

    def __init__(self, url='task-select2', *args, **kwargs):
        super().__init__(url, *args, **kwargs)


class TaskWidget(TaskMixin, ModelSelect2):
    pass


class TaskMultipleWidget(TaskMixin, ModelSelect2Multiple):
    pass
