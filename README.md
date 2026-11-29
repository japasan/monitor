# Simulador de monitor multiparamétrico — Hospital Universitario Dr. José Molina Orosa

Uso docente exclusivo. No es un producto sanitario ni permite monitorización de pacientes.

## Render
1. Subir los archivos de esta carpeta a un repositorio GitHub privado.
2. En Render crear un Web Service desde el repositorio (Python).
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn --workers 1 --threads 8 --bind 0.0.0.0:$PORT app:app`
5. No requiere variables de entorno. Usar una sola instancia y un solo worker.
6. Abrir la URL HTTPS asignada en el ordenador instructor y crear una sesión. Compartir únicamente el enlace del monitor con el segundo ordenador. Guardar en privado el enlace instructor que incluye una clave.

## Local
`python -m pip install -r requirements.txt` y `python app.py`. Abrir http://localhost:5000. Para una prueba en la misma red, usar la IP del servidor y puerto 5000, sujeto al cortafuegos. No exponer el servidor de desarrollo a internet.

## Uso
Enviar cambios tras editar valores o seleccionar un escenario rápido. Los valores numéricos pueden interpolarse en 0–60 segundos; ritmo y presencia de señal cambian inmediatamente. El monitor consulta cada 350 ms y advierte si pierde conexión. Pantalla completa desde el botón inferior. Los escenarios son ejemplos no ajustados automáticamente por edad. La FC representa la actividad eléctrica, no confirma pulso. Las ondas son sintéticas y esquemáticas; no reproducen todos los detalles fisiológicos. Las alarmas son visuales, de demostración, sin límites configurables por edad. No se simulan compresiones ni artefactos. Las sesiones están en memoria y se pierden al reiniciar el servidor. No introducir datos de pacientes. Para uso institucional, validar con el equipo de simulación y TI; no hay autenticación institucional ni auditoría.

## V2.0
Incluye PANI (valor manual, no ciclo automático de manguito), PAI con onda sintética, tono de pulso y alarma acústica (activar sonido en el monitor), perfiles ilustrativos por edad, artefactos RCP/movimiento, fases temporizadas en servidor, biblioteca SQLite compartida, notas y CSV de debriefing, y monitor incrustado. Las fases posteriores pueden sobrescribir cambios manuales; detener el escenario para evitarlo. La biblioteca es compartida entre instructores con sesión válida; no introducir datos reales. Para persistencia en Render, montar un disco y definir SCENARIO_DB=/var/data/scenarios.sqlite3. Sesiones y registro en memoria: exportar antes de reiniciar. Mantener un único worker. Los valores y ondas son docentes y no representan rangos clínicos validados.


## V3.0 — RX y Eco
Pestañas Monitor, RX y Eco en el instructor. RX permite mostrar la imagen aportada de membrana hialina en pantalla completa conservando su proporción. Neumotórax y Eco quedan pendientes de imágenes. Volver a Monitor restaura las ondas y valores actuales. La visualización es independiente de las constantes y de los escenarios; estos continúan mientras se muestra RX. Los sonidos se silencian durante RX. No requiere nuevas variables de entorno.

## V4.0
- Filtros RX/Eco por edad; membrana hialina neonatal; neumotórax pendiente y sin categoría hasta disponer de imagen.
- Para añadir vídeos MP4 o radiografías, colocar archivos en static/eco o static/rx y añadir una entrada en MEDIA de app.py con id único, label, category (neonate/infant/child/adult), kind (eco/rx) y file relativo a static. Usar material docente anonimizado.
- Límites inferior/superior de FC, SpO2, EtCO2, FR, PANI y PAI (sistólica, diastólica y media). Los valores iniciales por edad son decisiones de diseño docente, no límites clínicos validados. Seleccionar perfil carga límites en formulario; enviar cambios para aplicarlos.
- Alarmas visuales rojas intermitentes y acústicas; silenciar alarma conserva tono de pulso y rearma al cambiar el conjunto de alarmas. Botón de sonido alterna audio global local.
- Sin cambios de configuración Render. Pruebas de sintaxis únicamente; falta prueba funcional con Flask y navegadores.
