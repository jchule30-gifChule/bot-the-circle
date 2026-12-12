import os
from datetime import datetime, timedelta, timezone
from threading import Thread
import discord
from discord.ext import commands, tasks
from flask import Flask

# Zona horaria oficial de Argentina (UTC-3)
HORA_ARG = timezone(timedelta(hours=-3))

# Tomamos el Token de forma segura desde el panel de Render
TOKEN = os.getenv("DISCORD_TOKEN")
ID_CANAL_ALERTAS = 158138285059431766

# 0 = Lunes, 1 = Martes, 2 = Miércoles, 3 = Jueves, 4 = Viernes, 5 = Sábado, 6 = Domingo
CRONOGRAMA = [
    {
        "nombre": "Robo a negocio",
        "dias": [0, 2, 4, 6],  # lunes, miércoles, viernes, domingos
        "horas": ["21:00", "15:00"],
    },
    {
        "nombre": "Lancha Encallada",
        "dias": [0, 1, 4, 6],  # lunes, martes, viernes, domingos
        "horas": ["23:00", "13:00", "15:00", "17:00"],
    },
    {
        "nombre": "Elaboración de Metanfetamina Dia #1",
        "dias": [0],  # lunes
        "horas": ["04:00"],
    },
    {
        "nombre": "Elaboración de Metanfetamina Dia #2",
        "dias": [2],  # miércoles
        "horas": ["04:00"],
    },
    {
        "nombre": "Elaboración de Metanfetamina Dia #3",
        "dias": [4],  # viernes
        "horas": ["04:00"],
    },
    {
        "nombre": "Reparto de químicos",
        "dias": [0, 3],  # lunes, jueves
        "horas": ["11:00"],
    },
    {
        "nombre": "Reparto aéreo",
        "dias": [1, 4],  # martes, viernes
        "horas": ["06:00", "14:00", "19:00"],
    },
    {
        "nombre": "Mantenimiento de maquinas",
        "dias": [2, 4, 6],  # miércoles, viernes, domingo
        "horas": ["16:00"],
    },
    {
        "nombre": "Trafico de órganos",
        "dias": [1],  # martes
        "horas": ["16:00"],
    },
    {
        "nombre": "Mantenimiento de secuestrado",
        "dias": [0],  # lunes
        "horas": ["13:00"],
    },
    {
        "nombre": "Misión de trafico aéreo",
        "dias": [4, 6],  # viernes, domingo
        "horas": ["22:00", "07:00", "11:00"],
    },
    {
        "nombre": "Misión de trafico ilegal avanzado",
        "dias": [1, 2, 6],  # martes, miércoles, domingo
        "horas": ["04:00", "11:00", "18:00"],
    },
    {
        "nombre": "Dia de recompensa",
        "dias": [6],  # domingo
        "horas": ["04:00"],
    },
    {
        "nombre": "Trafico multiple",
        "dias": [5],  # sábado
        "horas": ["18:00"],
    },
    {
        "nombre": "Arraza con sus vehiculos",
        "dias": [5],  # sábado
        "horas": ["18:00"],
    },
]

app = Flask("")


@app.route("/")
@app.route("/health")
def home():
    return "Bot online", 200


def run_web_server():
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


def keep_alive():
    t = Thread(target=run_web_server, daemon=True)
    t.start()


class BotAlertas(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        allowed_mentions = discord.AllowedMentions(everyone=True)
        super().__init__(
            command_prefix="!", intents=intents, allowed_mentions=allowed_mentions
        )
        self.alertas_enviadas = {}

    async def setup_hook(self):
        if not self.revisar_horarios.is_running():
            self.revisar_horarios.start()
            print("Tarea revisar_horarios iniciada desde setup_hook.")

    async def on_ready(self):
        ahora_arg = datetime.now(HORA_ARG).strftime("%Y-%m-%d %H:%M:%S %Z")
        print(f"Bot conectado con éxito: {self.user} | Hora ARG (UTC-3): {ahora_arg}")
        if not self.revisar_horarios.is_running():
            self.revisar_horarios.start()

    @tasks.loop(minutes=1)
    async def revisar_horarios(self):
        ahora_arg = datetime.now(HORA_ARG)
        dia_actual = ahora_arg.weekday()
        print(f"[CHECK] {ahora_arg.strftime('%Y-%m-%d %H:%M:%S')} ARG (día {dia_actual})")

        canal = self.get_channel(ID_CANAL_ALERTAS)
        if canal is None:
            try:
                canal = await self.fetch_channel(ID_CANAL_ALERTAS)
            except discord.HTTPException as e:
                print(f"[ERROR CANAL] No se pudo obtener {ID_CANAL_ALERTAS}: {e}")
                return

        for actividad in CRONOGRAMA:
            if dia_actual not in actividad["dias"]:
                continue

            nombre = actividad["nombre"]

            for h_actividad in actividad["horas"]:
                hora_num, minuto_num = map(int, h_actividad.split(":"))
                fecha_actividad = ahora_arg.replace(
                    hour=hora_num, minute=minuto_num, second=0, microsecond=0
                )
                ts = int(fecha_actividad.timestamp())
                minutos_restantes = (fecha_actividad - ahora_arg).total_seconds() / 60

                clave_alerta = f"{nombre}_{h_actividad}_{ahora_arg.strftime('%Y-%m-%d')}"
                if clave_alerta not in self.alertas_enviadas:
                    self.alertas_enviadas[clave_alerta] = {
                        "30m": False,
                        "15m": False,
                        "activa": False,
                    }

                try:
                    if (
                        29.0 <= minutos_restantes < 30.5
                        and not self.alertas_enviadas[clave_alerta]["30m"]
                    ):
                        await canal.send(
                            f"⏳ **¡Atención @everyone!** Faltan **30 minutos** (<t:{ts}:R>) para la actividad: **{nombre}** (<t:{ts}:t> hora local). ¡Vayan preparándose!"
                        )
                        self.alertas_enviadas[clave_alerta]["30m"] = True
                        print(f"[ALERTA 30m] Enviada: {nombre} ({h_actividad})")

                    elif (
                        14.0 <= minutos_restantes < 15.5
                        and not self.alertas_enviadas[clave_alerta]["15m"]
                    ):
                        await canal.send(
                            f"⚠️ **¡Recordatorio @everyone!** Faltan **15 minutos** (<t:{ts}:R>) para la actividad: **{nombre}** (<t:{ts}:t> hora local). Conéctense al servidor."
                        )
                        self.alertas_enviadas[clave_alerta]["15m"] = True
                        print(f"[ALERTA 15m] Enviada: {nombre} ({h_actividad})")

                    elif (
                        -0.5 <= minutos_restantes < 1.0
                        and not self.alertas_enviadas[clave_alerta]["activa"]
                    ):
                        await canal.send(
                            f"🚀 **¡ACCIÓN @everyone!** La actividad **{nombre}** de las <t:{ts}:t> ya está **ACTIVA**. ¡A jugar!"
                        )
                        self.alertas_enviadas[clave_alerta]["activa"] = True
                        print(f"[ALERTA ACTIVA] Enviada: {nombre} ({h_actividad})")
                except discord.HTTPException as e:
                    print(f"[ERROR ENVÍO] '{nombre}' ({h_actividad}): {e}")

    @revisar_horarios.before_loop
    async def before_revisar_horarios(self):
        await self.wait_until_ready()


bot = BotAlertas()

if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("Falta la variable de entorno DISCORD_TOKEN.")
    keep_alive()
    bot.run(TOKEN)
