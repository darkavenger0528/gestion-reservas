# ✈️ Gestión Reservas — Sistema de Reservas de Vuelos

Aplicación web de reservas de vuelos desarrollada con **Flask (Python)**, base de datos **SQLite** y envío de confirmaciones por correo con **SendGrid**.

> Universidad EAN — Proyecto de Programación

---

## Funcionalidades

- Registro e inicio de sesión de usuarios con sesión expirable por inactividad
- Búsqueda de vuelos por origen, destino y fecha (ordenamiento por precio, horario o aerolínea)
- Reserva de vuelos con selección de número de pasajeros
- Proceso de pago simulado con tarjeta
- Confirmación de compra con código único
- Dashboard con historial de reservas
- Envío automático de correo de confirmación al reservar (vía SendGrid)
- Vuelos nacionales e internacionales generados automáticamente (próximos 30 días)

---

## Tecnologías

| Capa | Tecnología |
|---|---|
| Backend | Python 3.11 + Flask |
| Base de datos | SQLite |
| Frontend | HTML + Jinja2 + Bootstrap 5 |
| Correos | SendGrid |

---

## Instalación

```bash
# 1. Clonar el repositorio
git clone https://github.com/darkavenger0528/gestion-reservas.git
cd gestion-reservas

# 2. Crear y activar entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# 3. Instalar dependencias
pip install Flask sendgrid
```

---

## Configuración

Crea un archivo `.env` en la raíz del proyecto con tus credenciales de SendGrid:

```
SENDGRID_API_KEY=tu_api_key_aqui
SENDGRID_FROM=tu_correo_verificado@ejemplo.com
SENDGRID_TEMPLATE_ID=tu_template_id
```

Luego en `App.py`, asegúrate de leer las variables de entorno:

```python
import os
SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY", "")
SENDGRID_FROM = os.environ.get("SENDGRID_FROM", "")
SENDGRID_TEMPLATE_ID = os.environ.get("SENDGRID_TEMPLATE_ID", "")
```

> ⚠️ El archivo `.env` está en `.gitignore` y **nunca se sube a GitHub**.

---

## Ejecución

```bash
python App.py
```

Disponible en: **http://localhost:5000**

---

## Estructura del proyecto

```
.
├── App.py                    # Lógica principal (rutas, BD, correos)
├── templates/
│   ├── base.html             # Layout base
│   ├── index.html            # Página principal / búsqueda
│   ├── login.html            # Inicio de sesión
│   ├── register.html         # Registro de usuarios
│   ├── dashboard.html        # Panel de usuario
│   ├── search.html           # Resultados de búsqueda
│   ├── reserve.html          # Formulario de reserva
│   ├── payment.html          # Formulario de pago
│   ├── purchase_success.html # Confirmación de compra
│   └── reservations.html     # Historial de reservas
└── static/
    └── css/
        └── style.css         # Estilos personalizados
```

---

## Notas

- La base de datos se inicializa automáticamente al ejecutar por primera vez.
- Los vuelos cubren 10 ciudades colombianas y 10 destinos internacionales.
- Las sesiones expiran tras 15 minutos de inactividad.
