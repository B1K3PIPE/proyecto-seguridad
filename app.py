import os
import psycopg2
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime

# Inicializa la aplicación Flask
app = Flask(__name__)
CORS(app)

# --- Configuración de la Base de Datos ---
DB_NAME = "seguridad_db"
DB_USER = "postgres"
DB_PASSWORD = "1234"
DB_HOST = "localhost"
DB_PORT = "5432"

def get_db_connection():
    """Establece y retorna la conexión a la base de datos."""
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"Error al conectar con la base de datos: {e}")
        return None

# --- Otros Endpoints (No modificados) ---
@app.route('/api/accesos', methods=['GET'])
# ... (código get_accesos) ...
def get_accesos():
    print(" [GET] Solicitud para obtener el historial de accesos")
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Error de conexión a la BD"}), 500
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT marca, placa, propietario, fecha FROM accesos ORDER BY fecha DESC;")
        registros = cursor.fetchall()
        lista_registros = [
            {"marca": r[0], "placa": r[1], "propietario": r[2], "fecha": r[3].strftime('%Y-%m-%d %H:%M:%S')}
            for r in registros
        ]
        return jsonify(lista_registros)
    except Exception as e:
        print(f" Error al obtener datos: {e}")
        return jsonify({"error": "Error al obtener datos"}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/registrar-vehiculo', methods=['POST'])
# ... (código registrar_vehiculo) ...
def registrar_vehiculo():
    print(" [POST] Solicitud para registrar un vehículo")
    data = request.json
    marca, placa, propietario = data.get('marca'), data.get('placa'), data.get('propietario')
    
    if not all([marca, placa, propietario]):
        print(" Datos incompletos")
        return jsonify({"error": "Faltan datos en la solicitud"}), 400
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Error de conexión a la BD"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO accesos (marca, placa, propietario) VALUES (%s, %s, %s);",
            (marca, placa, propietario)
        )
        conn.commit()
        print(f" Nuevo vehículo registrado: {placa}")
        return jsonify({"mensaje": "Vehículo registrado exitosamente"}), 201
    except psycopg2.IntegrityError:
        conn.rollback()
        print(f" Error: La placa {placa} ya existe.")
        return jsonify({"error": "La placa ya está registrada."}), 409
    except Exception as e:
        conn.rollback()
        print(f" Error de BD: {e}")
        return jsonify({"error": f"Error al registrar: {e}"}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/verificar-acceso/<placa>', methods=['GET'])
# ... (código verificar_acceso) ...
def verificar_acceso(placa):
    print(f" [GET] Solicitud para verificar acceso de la placa: {placa}")
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Error de conexión a la BD"}), 500
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT propietario FROM accesos WHERE placa = %s;", (placa,))
        resultado = cursor.fetchone()
        
        if resultado:
            print(f" Acceso autorizado para la placa {placa}")
            return jsonify({"autorizado": True, "propietario": resultado[0]})
        else:
            print(f" Acceso denegado para la placa {placa}")
            return jsonify({"autorizado": False})
    except Exception as e:
        print(f" Error al verificar acceso: {e}")
        return jsonify({"error": "Error al verificar acceso"}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/residentes', methods=['GET'])
# ... (código get_residentes) ...
def get_residentes():
    print(" [GET] Solicitud para obtener el listado de residentes")
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Error de conexión a la BD"}), 500
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT nombre, apartamento, email, telefono FROM residentes;")
        residentes = cursor.fetchall()
        lista_residentes = [
            {"nombre": r[0], "apartamento": r[1], "email": r[2], "telefono": r[3]}
            for r in residentes
        ]
        return jsonify(lista_residentes)
    except Exception as e:
        print(f" Error al obtener residentes: {e}")
        return jsonify({"error": "Error al obtener residentes"}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/obligaciones/<int:id_residente>', methods=['GET'])
# ... (código get_obligaciones_residente) ...
def get_obligaciones_residente(id_residente):
    print(f" [GET] Solicitud para obtener obligaciones del residente {id_residente}")
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Error de conexión a la BD"}), 500
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id_obligacion, concepto, monto_deuda, monto_pagado, estado, fecha_limite
            FROM obligaciones 
            WHERE id_residente = %s
            ORDER BY fecha_limite ASC;
            """,
            (id_residente,)
        )
        obligaciones = cursor.fetchall()
        lista_obligaciones = [
            {
                "id": o[0], 
                "concepto": o[1], 
                "monto_deuda": float(o[2]),
                "monto_pagado": float(o[3]),
                "estado": o[4],
                "fecha_limite": o[5].strftime('%Y-%m-%d') if o[5] else None
            }
            for o in obligaciones
        ]
        return jsonify(lista_obligaciones)
    except Exception as e:
        print(f" Error al obtener obligaciones: {e}")
        return jsonify({"error": "Error al obtener obligaciones"}), 500
    finally:
        if conn:
            conn.close()

# --- Endpoint para Registrar Pagos (POST) ---
@app.route('/api/pagar-obligacion', methods=['POST'])
def registrar_pago():
    data = request.get_json()
    id_obligacion = data.get('id_obligacion')
    monto_pago = data.get('monto')
    referencia_pago = data.get('referencia') # <-- NUEVO CAMPO PARA EL COMPROBANTE
    
    print(f" [POST] Solicitud de registro de pago (En Revisión): Obligación {id_obligacion}, Monto {monto_pago}, Ref: {referencia_pago}")

    # Validaciones básicas
    if not id_obligacion or not monto_pago:
        return jsonify({"error": "Faltan datos (id_obligacion o monto)."}), 400
    
    if not referencia_pago or len(str(referencia_pago).strip()) < 5: # <-- NUEVA VALIDACIÓN
        return jsonify({"error": "Falta la referencia o comprobante de pago."}), 400
    
    try:
        monto_pago = float(monto_pago)
        if monto_pago <= 0:
            raise ValueError
    except ValueError:
        return jsonify({"error": "El monto debe ser un número positivo."}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Error de conexión a la BD"}), 500
    
    try:
        cursor = conn.cursor()
        
        # 1. Obtener estado y montos actuales de la obligación
        cursor.execute(
            "SELECT monto_deuda, monto_pagado, estado, concepto FROM obligaciones WHERE id_obligacion = %s FOR UPDATE;", 
            (id_obligacion,)
        )
        obligacion = cursor.fetchone()
        
        if not obligacion:
            return jsonify({"error": "Obligación no encontrada"}), 404

        estado = obligacion[2]
        concepto = obligacion[3]

        if estado in ('Pagado', 'En Revisión'): # <-- COMPROBACIÓN DE NUEVO ESTADO
            return jsonify({"mensaje": f"La obligación '{concepto}' ya está completamente pagada o en proceso de revisión."}), 200

        # 2. Cambiar el estado a 'En Revisión' 
        # NOTA: No actualizamos monto_pagado. Eso lo hará el administrador al validar.
        nuevo_estado = 'En Revisión'
        
        # 3. Actualizar la obligación solo con el nuevo estado
        cursor.execute(
            """
            UPDATE obligaciones 
            SET estado = %s
            WHERE id_obligacion = %s;
            """,
            (nuevo_estado, id_obligacion)
        )
        
        conn.commit()
        
        return jsonify({
            "success": True, 
            "mensaje": f"Registro de pago de ${monto_pago:.2f} para '{concepto}' enviado. Estado: **{nuevo_estado}**. Será validado por el administrador con la Referencia: {referencia_pago}"
        })

    except Exception as e:
        print(f" Error al registrar el pago: {e}")
        conn.rollback()
        return jsonify({"error": "Error interno al procesar el pago"}), 500
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    app.run(debug=True, port=5000)