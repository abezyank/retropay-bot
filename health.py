"""Инциденты: уведомления владельцу, повторы с растущей паузой, проверка восстановления."""
import re, time
from datetime import datetime

HINTS = {
    "PostgreSQL": "Проверь на neon.com, не кончился ли лимит, и DATABASE_URL в Render.",
    "Telegram": "Проверь, что бот админ канала с правом публикации, а CHANNEL и BOT_TOKEN верны.",
    "Публикация": "Открой канал и проверь права бота. Подробности в Logs на Render.",
    "Отбор (Groq)": "Проверь GROQ_KEY и лимиты на console.groq.com.",
    "Тексты (Groq)": "Проверь GROQ_KEY и лимиты на console.groq.com.",
    "Расписание": "Отправь /status и /news, посмотри очередь.",
    "Epic": "Сайт Epic не отвечает: раздачу можно выложить через /post.",
    "Источники": "Отправь /sources и убери нерабочие адреса.",
}

class Monitor:
    def __init__(self, send, edit, save, tz, name, secrets, limit=5, notify=True, autofix=True):
        self.send, self.edit, self.save = send, edit, save
        self.tz, self.name, self.secrets = tz, name, [s for s in secrets if s]
        self.limit, self.notify, self.autofix = limit, notify, autofix
        self.open, self.outbox = {}, []

    def now(self):
        return datetime.now(self.tz).strftime("%d.%m.%Y %H:%M МСК")

    def clean(self, text):
        """Токены и пароли не должны попадать в сообщения и историю."""
        text = str(text) or "без описания"
        for s in self.secrets:
            text = text.replace(s, "***")
        return re.sub(r"postgres(ql)?://\S+|bot\d+:[\w-]+|gsk_\w+", "***", text)[:700]

    def record(self, module, kind, text):
        try:
            self.save(module, kind, self.clean(text))
        except Exception as err:  # база может быть как раз тем, что сломалось
            print("История ошибок не записана:", type(err).__name__, flush=True)

    async def say(self, text):
        if not self.notify:
            return None
        self.outbox.append(text)
        return await self.flush()

    async def flush(self):
        """Пока Telegram недоступен, сообщения ждут в очереди."""
        last = None
        while self.outbox:
            try:
                last = await self.send(self.outbox[0])
            except Exception as err:
                print("Уведомление отложено:", type(err).__name__, flush=True)
                del self.outbox[:-30]
                return None
            self.outbox.pop(0)
        return last

    def card(self, module, i):
        status = ("Выполняется автоматическое исправление." if self.autofix and i["attempts"] < self.limit
                  else "Нужно ручное вмешательство.")
        extra = f"\n🔁 Повторений: {i['count']}" if i["count"] > 1 else ""
        return (f"🚨 ОБНАРУЖЕНА ОШИБКА\n\n🤖 Бот: {self.name}\n\n📍 Модуль: {module}\n\n❌ Ошибка: {i['error']}\n\n"
                f"🕒 Время: {i['opened']}\n\n🔧 Статус: {status}\n\n"
                f"🔄 Попытка исправления: {max(i['attempts'], 1)}/{self.limit}{extra}")

    async def fail(self, module, error):
        error = self.clean(error)
        print("Ошибка:", module, error, flush=True)
        i = self.open.get(module)
        if i is None:
            i = self.open[module] = {"error": error, "opened": self.now(), "attempts": 0, "count": 1,
                                     "next": time.time() + 30, "seen": time.time(), "edited": time.time(),
                                     "manual": False, "msg": None}
            self.record(module, "ошибка", error)
            i["msg"] = await self.say(self.card(module, i))
            return
        i.update(error=error, count=i["count"] + 1, seen=time.time())
        if i["msg"] and time.time() - i["edited"] >= 300:  # без спама: правим первое сообщение
            i["edited"] = time.time()
            try:
                await self.edit(i["msg"], self.card(module, i))
            except Exception:
                pass

    async def ok(self, module, solution="повторная проверка прошла успешно"):
        i = self.open.pop(module, None)
        if i is None:
            return
        self.record(module, "исправлено", solution)
        await self.say(f"✅ ОШИБКА УСПЕШНО ИСПРАВЛЕНА\n\n🤖 Бот: {self.name}\n\n📍 Модуль: {module}\n\n"
                       f"❌ Проблема: {i['error']}\n\n🔧 Решение: {solution}\n\n"
                       f"🔄 Попыток исправления: {i['attempts']}\n\n🕒 Восстановление: {self.now()}\n\n"
                       "🟢 Статус: Работа полностью восстановлена.\n\n📢 Публикации продолжаются в штатном режиме.")

    async def tick(self, probes):
        """probes[модуль]() возвращает описание решения, None (проверить пока нечем) или бросает ошибку."""
        await self.flush()
        for module, i in list(self.open.items()):
            probe = probes.get(module)
            if probe is None:  # разовая ошибка: не повторялась полчаса - закрываем без заявлений об исправлении
                if time.time() - i["seen"] > 1800:
                    del self.open[module]
                continue
            if not self.autofix or time.time() < i["next"]:
                continue
            try:
                solution = await probe()
            except Exception as err:
                i["attempts"] += 1
                i.update(error=self.clean(err), next=time.time() + min(30 * 2 ** i["attempts"], 1800))
                self.record(module, f"попытка {i['attempts']} не удалась", err)
            else:
                if solution:
                    i["attempts"] += 1
                    await self.ok(module, solution)
                    continue
                i["next"] = time.time() + 300
            if i["attempts"] >= self.limit and not i["manual"]:
                i["manual"] = True
                await self.say(f"🛑 АВТОИСПРАВЛЕНИЕ НЕ ПОМОГЛО\n\n📍 Модуль: {module}\n❌ Причина: {i['error']}\n"
                               f"👉 Что сделать: {HINTS.get(module, 'Открой Logs на Render и пришли строки с ошибкой.')}\n\n"
                               "Дальше проверяю раз в 30 минут и напишу, если заработает.")

    def summary(self):
        return "\n".join(f"• {m}: {i['error'][:150]} (повторов {i['count']})" for m, i in self.open.items())
