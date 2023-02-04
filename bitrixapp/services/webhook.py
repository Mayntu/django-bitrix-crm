from typing import Optional


# TODO точно ли строки могут быть? может в int сразу преобразовывать?
def get_entity_id_from_webhook(webhook_data: dict) -> str:
    if 'data' in webhook_data:
        data = webhook_data['data']
    elif 'EVENT_DATA' in webhook_data:
        data = webhook_data['EVENT_DATA']
    else:
        raise NotImplementedError()

    # calendar
    if 'id' in data:
        return str(data['id']).strip()
    # user
    if 'ID' in data:
        return str(data['ID']).strip()
    # crm
    if 'FIELDS' in data:
        return str(data['FIELDS']['ID']).strip()
    # task
    for key in ['FIELDS_BEFORE', 'FIELDS_AFTER']:
        try:
            return str(data[key]['ID']).strip()
        except (KeyError, TypeError):
            continue

    raise NotImplementedError()


def get_entity_type_id_from_webhook(webhook_data: dict) -> Optional[int]:
    if 'data' in webhook_data:
        data = webhook_data['data']
    elif 'EVENT_DATA' in webhook_data:
        data = webhook_data['EVENT_DATA']
    else:
        raise NotImplementedError()

    if 'ENTITY_TYPE_ID' in data:
        return int(data['ENTITY_TYPE_ID'])

    if 'FIELDS' in data and 'ENTITY_TYPE_ID' in data['FIELDS']:
        return int(data['FIELDS']['ENTITY_TYPE_ID'])

    return None
