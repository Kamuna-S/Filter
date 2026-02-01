# ? Автор: Kamuna
# meta developer: @QModules

import asyncio
import logging
import random


from telethon import events, types


from .. import loader, main, utils


logger = logging.getLogger(__name__)


@loader.tds
class FiltersMod(loader.Module):


    strings = {
        "name": "Filters",
        "_cls_doc": "Модуль фильтров с поддержкой нескольких сообщений на один триггер"
    }


    def __init__(self):
        self._me = None


    async def client_ready(self, client, db):
        self.db = db
        self.client = client
        self._me = await client.get_me()


        # Просто добавляем обработчик
        # Telethon нормально обрабатывает повторные добавления одного и того же
        client.add_event_handler(
            self.watchout,
            events.NewMessage(forwards=False)
        )


    async def flcmd(self, message):
        raw = utils.get_args_raw(message).strip()
        if not raw:
            return await utils.answer(message, "<b>Укажи хотя бы название фильтра</b>")


        if "," in raw:
            trigger, value = raw.split(",", 1)
            trigger = trigger.strip()
            value = value.strip()
        else:
            trigger = raw.strip()
            value = ""


        chat_id = str(utils.get_chat_id(message))
        filters = self.db.get(main.__name__, "filters", {})
        filters.setdefault(chat_id, {})


        if message.is_reply:
            reply = await message.get_reply_message()
            asset_id = await self.db.store_asset(reply)
        elif value:
            asset_id = await self.db.store_asset(value)
        else:
            return await utils.answer(message, "<b>Нужен либо реплай, либо текст после запятой</b>")


        if trigger not in filters[chat_id]:
            filters[chat_id][trigger] = []


        filters[chat_id][trigger].append(asset_id)
        self.db.set(main.__name__, "filters", filters)


        count = len(filters[chat_id][trigger])
        await utils.answer(message, f"<b>Добавлено в фильтр</b> <code>{trigger}</code>\nВсего: {count}")


    async def filtercmd(self, message):
        trigger = utils.get_args_raw(message).strip()
        if not trigger:
            return await utils.answer(message, "<b>Укажи название фильтра</b>")


        if not message.is_reply:
            return await utils.answer(message, "<b>Нужно ответить реплаем на сообщение</b>")


        chat_id = str(utils.get_chat_id(message))
        filters = self.db.get(main.__name__, "filters", {})
        filters.setdefault(chat_id, {})


        reply = await message.get_reply_message()
        asset_id = await self.db.store_asset(reply)


        if trigger not in filters[chat_id]:
            filters[chat_id][trigger] = []


        filters[chat_id][trigger].append(asset_id)
        self.db.set(main.__name__, "filters", filters)


        count = len(filters[chat_id][trigger])
        await utils.answer(message, f"<b>Сохранено в фильтр</b> <code>{trigger}</code>\nВсего: {count}")


    async def stcmd(self, message):
        trigger = utils.get_args_raw(message).strip()
        if not trigger:
            return await utils.answer(message, "<b>Укажи название фильтра для удаления</b>")


        chat_id = str(utils.get_chat_id(message))
        filters = self.db.get(main.__name__, "filters", {})


        if chat_id in filters and trigger in filters[chat_id]:
            del filters[chat_id][trigger]
            self.db.set(main.__name__, "filters", filters)
            await utils.answer(message, f"<b>Фильтр</b> <code>{trigger}</code> <b>удалён</b>")
        else:
            await utils.answer(message, f"<b>Фильтр</b> <code>{trigger}</code> <b>не найден</b>")


    async def stallcmd(self, message):
        chat_id = str(utils.get_chat_id(message))
        filters = self.db.get(main.__name__, "filters", {})


        if chat_id in filters and filters[chat_id]:
            del filters[chat_id]
            self.db.set(main.__name__, "filters", filters)
            await utils.answer(message, "<b>Все фильтры в этом чате удалены</b>")
        else:
            await utils.answer(message, "<b>В этом чате нет фильтров</b>")


    async def fltscmd(self, message):
        chat_id = str(utils.get_chat_id(message))
        filters = self.db.get(main.__name__, "filters", {})


        if chat_id not in filters or not filters[chat_id]:
            return await utils.answer(message, "<b>В этом чате нет сохранённых фильтров</b>")


        result = ["<b>Фильтры в этом чате:</b>\n"]
        for trig, items in sorted(filters[chat_id].items()):
            result.append(f"  • <code>{trig}</code>  ({len(items)} шт.)")


        await utils.answer(message, "\n".join(result))


    async def watchout(self, message: types.Message):
        if not message.text:
            return


        chat_id = str(utils.get_chat_id(message))
        filters = self.db.get(main.__name__, "filters", {})


        if chat_id not in filters:
            return


        text_lower = message.raw_text.lower()
        words = text_lower.split()


        for trigger, asset_list in filters[chat_id].items():
            if trigger.lower() not in words:
                continue


            for asset_id in asset_list:
                try:
                    saved = await self.db.fetch_asset(asset_id)
                    if not saved:
                        continue


                    await message.reply(
                        file=saved.media,
                        message=saved.text or saved.message or "",
                        link_preview=not bool(saved.media)
                    )


                    await asyncio.sleep(0.45 + random.uniform(0, 0.35))


                except Exception as e:
                    logger.exception(f"Ошибка отправки части фильтра '{trigger}': {e}")