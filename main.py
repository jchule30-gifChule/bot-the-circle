import discord
from discord.ext import tasks, commands
from datetime import datetime, timezone
import os
from flask import Flask
from threading import Thread

# Tomamos el Token de forma segura desde las variables de Render
TOKEN = os.getenv('DISCORD_TOKEN')
ID_CANAL_ALERTAS = 158138285059431766

app = Flask('')

@app.route('/')
def home():
    return "Bot online"

def run_web_server():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run_web_server)
    t.start()

CRONOGRAMA = [
    {"nombre": "Robo a negocio", "dias":, "horas": ["00:00", "12:00"]},
    {"nombre": "Lancha Encallada", "dias":, "horas": ["02:00", "16:00", "18:00", "20:00"]},
    {"nombre": "Elaboración de Metanfetamina Dia #1", "dias":, "horas": ["07:00"]},
    {"nombre": "Elaboración de Metanfetamina Dia #2", "dias":, "horas": ["07:00"]},
    {"nombre": "Elaboración de Metanfetamina Dia #3", "dias":, "horas": ["07:00"]},
    {"nombre": "Reparto de químicos", "dias":, "horas": ["14:00"]},
    {"nombre": "Reparto aéreo", "dias":, "horas": ["09:00", "17:00", "22:00"]},
    {"nombre": "Mantenimiento de maquinas", "dias":, "horas": ["19:00"]},
    {"nombre": "Trafico de órganos", "dias":, "horas": ["19:00"]},
    {"nombre": "Mantenimiento de secuestrado", "dias":, "horas": ["16:00"]},
    {"nombre": "Misión de trafico aéreo", "dias":, "horas": ["01:00", "10:00", "14:00"]},
    {"nombre": "Misión de trafico ilegal avanzado", "dias":, "horas": ["07:00", "14:00", "21:00"]},
    {"nombre": "Dia de recompensa", "dias":, "horas": ["07:00"]}
]

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
alertas_enviadas = {}

@bot.event
async def on_ready():
    print(f'Bot conectado con éxito: {bot.user.name}')
    if not revisar_horarios.is_running():
        revisar_horarios.start()

@tasks.loop(minutes=1)
async def revisar_horarios():
    canal = bot.get_channel(ID_CANAL_ALERTAS)
    if not canal:
        return

    ahora_utc = datetime.now(timezone.utc)
    dia_actual = ahora_utc.weekday()

    for actividad in CRONOGRAMA:
        if dia_actual not in actividad["dias"]:
            continue

        nombre = actividad["nombre"]

        for h_actividad in actividad["horas"]:
            partes_hora = list(map(int, h_actividad.split(":")))
            fecha_actividad = ahora_utc.replace(hour=partes_hora[0], minute=partes_hora[1], second=0, microsecond=0)

            diferencia = fecha_actividad - ahora_utc
            minutos_restantes = diferencia.total_seconds() / 60

            clave_alerta = f"{nombre}_{h_actividad}_{ahora_utc.strftime('%Y-%m-%d')}"
            if clave_alerta not in alertas_enviadas:
                alertas_enviadas[clave_alerta] = {"30m": False, "15m": False, "activa": False}

            if 29.0 <= minutos_restantes < 30.5 and not alertas_enviadas[clave_alerta]["30m"]:
                await canal.send(f"⏳ **¡Atención @everyone!** Faltan **30 minutos** para la actividad: **{nombre}** (`{h_actividad} UTC`). ¡Vayan preparándose!")
                alertas_enviadas[clave_alerta]["30m"] = True

            elif 14.0 <= minutos_restantes < 15.5 and not alertas_enviadas[clave_alerta]["15m"]:
                await canal.send(f"⚠️ **¡Recordatorio @everyone!** Faltan **15 minutos** para la actividad: **{nombre}** (`{h_actividad} UTC`). Conéctense al servidor.")
                alertas_enviadas[clave_alerta]["15m"] = True

            elif -0.5 <= minutos_restantes < 1.0 and not alertas_enviadas[clave_alerta]["activa"]:
                await canal.send(f"🚀 **¡ACCIÓN @everyone!** La actividad **{nombre}** de las `{h_actividad} UTC` ya está **ACTIVA**. ¡A jugar!")
                alertas_enviadas[clave_alerta]["activa"] = True

if __name__ == "__main__":
    keep_alive()
    bot.run(TOKEN)
