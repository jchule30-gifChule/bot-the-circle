import discord
from discord.ext import commands, tasks
from datetime import datetime, timedelta
import pytz

# ================= CONFIGURACIÓN =================
TOKEN = "MTU4MTMzNzIwOTA5NTg1MjE5NQ.GRa8KL.Spy1GFEg93kzBn1azzvKQBu8SRa8VgZd2DpV4Y"
CANAL_ALERTAS_ID = 1581382850593431766
ZONA_HORARIA = "America/Argentina/Buenos_Aires"

# Días de la semana en Python:
# 0 = lunes, 1 = martes, 2 = miércoles, 3 = jueves, 4 = viernes, 5 = sábado, 6 = domingo
ACTIVIDADES = [
    {
        "nombre": "Robo a negocio",
        "dias": [0, 2, 4, 6],  # lunes, miércoles, viernes, domingos
        "horas": ["15:00", "21:00"],
    },
    {
        "nombre": "Lancha Encallada",
        "dias": [0, 1, 4, 6],  # lunes, martes, viernes, domingos
        "horas": ["13:00", "15:00", "17:00", "23:00"],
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
        "horas": ["07:00", "11:00", "22:00"],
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
]
# =================================================

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
alertas_enviadas = set()


def construir_condiciones_evento(dt_evento: datetime, hora_str: str, nombre: str):
    dt_30_antes = dt_evento - timedelta(minutes=30)
    dt_15_antes = dt_evento - timedelta(minutes=15)

    return [
        (
            "30m",
            dt_30_antes,
            f"⏳ **¡Faltan 30 minutos!** Prepárense para **{nombre}** (Inicia a las {hora_str}).",
        ),
        (
            "15m",
            dt_15_antes,
            f"⚠️ **¡Faltan 15 minutos!** Últimos preparativos para **{nombre}** (Inicia a las {hora_str}).",
        ),
        (
            "0m",
            dt_evento,
            f"🚨 **¡ACTIVIDAD ACTIVA!** Ha comenzado **{nombre}** en la ciudad.",
        ),
    ]


@bot.event
async def on_ready():
    print(f"✅ Bot conectado como {bot.user}")
    if not verificar_actividades.is_running():
        verificar_actividades.start()


@tasks.loop(seconds=30)
async def verificar_actividades():
    tz = pytz.timezone(ZONA_HORARIA)
    ahora = datetime.now(tz)
    hora_actual_str = ahora.strftime("%H:%M")

    # Limpia claves antiguas (de más de 2 días) para mantener el conjunto ligero
    if len(alertas_enviadas) > 500:
        limite_fecha = (ahora.date() - timedelta(days=2)).isoformat()
        alertas_enviadas.difference_update(
            {clave for clave in alertas_enviadas if clave.split("_", 1)[0] < limite_fecha}
        )

    canal = bot.get_channel(CANAL_ALERTAS_ID)
    if not canal:
        print("⚠️ No se encontró el canal. Verifica el CANAL_ALERTAS_ID o los permisos del bot.")
        return

    # Revisa la fecha de hoy y la de mañana para cubrir avisos nocturnos de eventos tras medianoche
    fechas_a_evaluar = [ahora.date(), ahora.date() + timedelta(days=1)]

    for fecha_evento in fechas_a_evaluar:
        dia_semana_evento = fecha_evento.weekday()

        for act in ACTIVIDADES:
            if dia_semana_evento not in act["dias"]:
                continue

            nombre = act["nombre"]

            for hora_str in act["horas"]:
                hora_evento = datetime.strptime(hora_str, "%H:%M").time()
                dt_evento = tz.localize(datetime.combine(fecha_evento, hora_evento))

                condiciones = construir_condiciones_evento(dt_evento, hora_str, nombre)

                for etiqueta, dt_objetivo, mensaje in condiciones:
                    # La alerta se dispara cuando coincide el minuto exacto (y no se pasó hace más de 30s)
                    diferencia_segundos = (ahora - dt_objetivo).total_seconds()
                    clave_unica = f"{fecha_evento.isoformat()}_{nombre}_{hora_str}_{etiqueta}"

                    if 0 <= diferencia_segundos < 30 and clave_unica not in alertas_enviadas:
                        embed = discord.Embed(
                            title="📢 Alerta de Actividad - Roleplay",
                            description=mensaje,
                            color=discord.Color.red() if etiqueta == "0m" else discord.Color.orange(),
                        )
                        embed.set_footer(text=f"Hora Argentina (UTC-3): {hora_actual_str}")

                        await canal.send(
                            content="@everyone",
                            embed=embed,
                            allowed_mentions=discord.AllowedMentions(everyone=True),
                        )
                        alertas_enviadas.add(clave_unica)


@verificar_actividades.before_loop
async def before_verificar():
    await bot.wait_until_ready()


bot.run(TOKEN)
