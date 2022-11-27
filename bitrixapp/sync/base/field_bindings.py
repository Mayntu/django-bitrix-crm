from oauth_client.models import Integration


class FieldBindingsMixin:
    #: обрабатываемый тип (ключ SyncMapping): crm_deal, crm_item, task и т.п.
    entity: str

    def handle_field_bindings(self, integration: Integration, valid_data: dict,
                              **kwargs) -> dict:
        # для проектов, где модели биндингов только абстрактные
        if not hasattr(self, 'entity') or \
                not hasattr(integration, 'field_bindings'):
            return valid_data

        q = {'bitrix_field__bitrix_type__entity': self.entity}
        if 'entity_type_id' in kwargs:
            q['bitrix_field__bitrix_type__entity_type_id'] = kwargs['entity_type_id']

        field_bindings = integration.field_bindings \
            .filter(**q) \
            .prefetch_related('bitrix_field', 'local_field', 'value_bindings')

        for fb in field_bindings:
            # FIXME работать будет только при наличии save_raw=True
            if fb.bitrix_field.name in valid_data.get('raw_data', {}):
                value = valid_data['raw_data'][fb.bitrix_field.name]
                value_bindings = fb.value_bindings.all()
                if value_bindings:
                    for vb in value_bindings:
                        # FIXME чую потенциальные косяки с приведением типов,
                        #  поэтому пока всё в строки преобразовываем
                        if str(value) == str(vb.bitrix_value):
                            # FIXME похоже, для таких случаев надо привязывать
                            #  к local_value сам объект
                            model = fb.local_field.content_type.model_class()
                            field = model._meta.get_field(fb.local_field.name)
                            related_model = field.related_model
                            if related_model:
                                value = related_model.objects \
                                    .filter(id=vb.local_value) \
                                    .first()
                            else:
                                value = vb.local_value
                            break
                    else:
                        # если биндинги значений есть, но ни одно не совпало,
                        # то пропускаем преобразование этого поля, т.к.
                        # значение всё равно не подойдёт для поля в модели
                        continue
                # FIXME данные нуждаются в очистке, если они не прошли через
                #  сопоставление значений
                valid_data[fb.local_field.name] = value

        return valid_data
