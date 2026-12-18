from unittest.mock import AsyncMock
import pytest
from app.telegram import Telegram
from app.core import Store

@pytest.mark.asyncio
@pytest.mark.parametrize('media',[[],['a.jpg'],['a.jpg','b.jpg'],[str(i)+'.jpg' for i in range(10)]])
async def test_message_album_routing(tmp_path,media):
    t=Telegram(Store(tmp_path)); t.client=AsyncMock(); t.client.is_user_authorized.return_value=True
    await t.send(123,media,'说明')
    if media:
        t.client.send_file.assert_awaited_once_with(123,media if len(media)>1 else media[0],caption='说明',parse_mode=None,force_document=False)
    else: t.client.send_message.assert_awaited_once_with(123,'说明',parse_mode=None)
