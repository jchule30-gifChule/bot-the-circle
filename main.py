import os
from datetime import datetime, timezone
from threading import Thread
import discord
from discord.ext import commands, tasks
from flask import Flask

# Tomamos el Token de forma segura desde el panel de Render
TOKEN = os.getenv("DISCORD_TOKEN")
ID_CANAL_ALERTAS = 158138285059431766

# 0 = Lunes, 1 = Martes, 2 = Miércoles, 3 = Jueves, 4 = Viernes, 5 = Sábado, 6 = Domingo
CRONOGRAMA = [
    {
        "nombre": "Robo a negocio",
        "dias": [0, 2, 4, 6],  # lunes, miércoles, viernes, domingos
        "horas": ["00:00", "12:00"],
    },
    {
        "nombre": "Lancha Encallada",
        "dias": [0, 1, 4, 6],  # lunes, martes, viernes, domingos
        "horas": ["02:00", "16:00", "18:00", "20:00"],
    },
    {
        "nombre": "Elaboración de Metanfetamina Dia #1",
        "dias": [0],  # lunes
        "horas": ["07:00"],
    },
    {
        "nombre": "Elaboración de Metanfetamina Dia #2",
        "dias": [2],  # miércoles
        "horas": ["07:00"],
    },
    {
        "nombre": "Elaboración de Metanfetamina Dia #3",
        "dias": [4],  # viernes
        "horas": ["07:00"],
    },
    {
        "nombre": "Reparto de químicos",
        "dias": [0, 3],  # lunes, jueves
        "horas": ["14:00"],
    },
    {
        "nombre": "Reparto aéreo",
        "dias": [1, 4],  # martes, viernes
        "horas": ["09:00", "17:00", "22:00"],
    },
    {
        "nombre": "Mantenimiento de maquinas",
        "dias": [2, 4, 6],  # miércoles, viernes, domingo
        "horas": ["19:00"],
    },
    {
        "nombre": "Trafico de órganos",
        "dias": [1],  # martes
        "horas": ["19:00"],
    },
    {
        "nombre": "Mantenimiento de secuestrado",
        "dias": [0],  # lunes
        "horas": ["16:00"],
    },
    {
        "nombre": "Misión de trafico aéreo",
        "dias": [4, 6],  # viernes, domingo
        "horas": ["01:00", "10:00", "14:00"],
    },
    {
        "nombre": "Misión de trafico ilegal avanzado",
        "dias": [1, 2, 6],  # martes, miércoles, domingo
        "horas": ["07:00", "14:00", "21:00"],
    },
    {
        "nombre": "Dia de recompensa",
        "dias": [6],  # domingo
        "horas": ["07:00"],
    },
    {
        "nombre": "Busqueda acuatica",
        "dias": [5],  # sábado
        "horas": ["20:00"],
    },
]

app = Flask("")


@app.route("/")
def home():
    return "Bot online"


def run_web_server():
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


def keep_alive():
    t = Thread(target=run_web_server, daemon=True)
    t.start()


intents = discord.Intents.default()
allowed_mentions = discord.AllowedMentions(everyone=True)
bot = commands.Bot(command_prefix="!", intents=intents, allowed_mentions=allowed_mentions)
alertas_enviadas = {}


@bot.event
async def on_ready():
    print(f"Bot conectado con éxito: {bot.user.name}")
    if not revisar_horarios.is_running():
        revisar_horarios.start()


@tasks.loop(minutes=1)
async def revisar_horarios():
    canal = bot.get_channel(ID_CANAL_ALERTAS)
    if canal is None:
        try:
            canal = await bot.fetch_channel(ID_CANAL_ALERTAS)
        except discord.HTTPException:
            return

    ahora_utc = datetime.now(timezone.utc)
    dia_actual = ahora_utc.weekday()

    for actividad in CRONOGRAMA:
        if dia_actual not in actividad["dias"]:
            continue

        nombre = actividad["nombre"]

        for h_actividad in actividad["horas"]:
            hora_num, minuto_num = map(int, h_actividad.split(":"))
            fecha_actividad = ahora_utc.replace(
                hour=hora_num, minute=minuto_num, second=0, microsecond=0
            )

            minutos_restantes = (fecha_actividad - ahora_utc).total_seconds() / 60

            clave_alerta = f"{nombre}_{h_actividad}_{ahora_utc.strftime('%Y-%m-%d')}"
            if clave_alerta not in alertas_enviadas:
                alertas_enviadas[clave_alerta] = {
                    "30m": False,
                    "15m": False,
                    "activa": False,
                }

            if 29.0 <= minutos_restantes < 30.5 and not alertas_enviadas[clave_alerta]["30m"]:
                await canal.send(
                    f"⏳ **¡Atención @everyone!** Faltan **30 minutos** para la actividad: **{nombre}** (`{h_actividad} UTC`). ¡Vayan preparándose!"
                )
                alertas_enviadas[clave_alerta]["30m"] = True

            elif 14.0 <= minutos_restantes < 15.5 and not alertas_enviadas[clave_alerta]["15m"]:
                await canal.send(
                    f"⚠️ **¡Recordatorio @everyone!** Faltan **15 minutos** para la actividad: **{nombre}** (`{h_actividad} UTC`). Conéctense al servidor."
                )
                alertas_enviadas[clave_alerta]["15m"] = True

            elif -0.5 <= minutos_restantes < 1.0 and not alertas_enviadas[clave_alerta]["activa"]:
                await canal.send(
                    f"🚀 **¡ACCIÓN @everyone!** La actividad **{nombre}** de las `{h_actividad} UTC` ya está **ACTIVA**. ¡A jugar!"
                )
                alertas_enviadas[clave_alerta]["activa"] = True


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("Falta la variable de entorno DISCORD_TOKEN.")
    keep_alive()
    bot.run(TOKEN)
