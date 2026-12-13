# -*- coding: utf-8 -*-
"""
🌸 Hana IA — Versión OpenRouter con comprobación de contenido
"""

from flask import Flask, render_template_string, request, jsonify
import requests
import os

app = Flask(__name__)

NOMBRE = "Hana"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO = "mistralai/mistral-nemo"

PROMPT_SISTEMA = f"""Eres {NOMBRE}, asistente personal inteligente.
Hablas en español, clara, amable y breve. Recuerda nuestra conversación."""

historial = [{"role": "system", "content": PROMPT_SISTEMA}]

PAGINA_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{nombre}} — Tu Asistente IA</title>
    <style>
        *{margin:0;padding:0;box-sizing:border-box;font-family:'Segoe UI',sans-serif}
        body{background:linear-gradient(135deg,#0f172a,#1e293b);min-height:100vh;padding:20px}
        .caja{max-width:700px;margin:0 auto}
        h1{color:#f472b6;text-align:center;margin-bottom:5px}
        .nube{color:#22c55e;font-size:14px;text-align:center;margin-bottom:5px}
        .sub{text-align:center;color:#94a3b8;margin-bottom:20px;font-size:14px}
        .chat{background:#1e293b;border-radius:16px;padding:20px;height:500px;overflow-y:auto;margin-bottom:20px;border:1px solid #334155}
        .msg{margin-bottom:12px;padding:12px 16px;border-radius:12px;max-width:85%;line-height:1.5}
        .tu{background:#3b82f6;color:#fff;margin-left:auto}
        .hana{background:#334155;color:#e2e8f0;margin-right:auto}
        .fila{display:flex;gap:10px}
        input{flex:1;padding:14px 18px;border-radius:12px;border:none;font-size:16px;background:#1e293b;color:#fff;border:1px solid #475569}
        button{padding:14px 16px;border:none;border-radius:12px;font-weight:bold;cursor:pointer}
        .enviar{background:#f472b6;color:#1e293b}
        .voz{background:#22d3ee;color:#0f172a}
        .cargando{color:#94a3b8;font-style:italic}
        .estado{text-align:center;color:#94a3b8;font-size:13px;margin-top:10px}
    </style>
</head>
<body>
    <div class="caja">
        <h1>🌸 {{nombre}}</h1>
        <p class="nube">☁️ En la nube — 24/7</p>
        <p class="sub">Funciona sin tu PC encendido ✅</p>
        <div class="chat" id="chat"></div>
        <div class="fila">
            <input type="text" id="texto" placeholder="Escribe algo...">
            <button class="enviar" onclick="enviar()">Enviar</button>
            <button class="voz" id="bVoz" onclick="voz()">🔊</button>
        </div>
        <div class="estado" id="eVoz">Voz activada</div>
    </div>

    <script>
        let vozActiva = true;
        function voz(){
            vozActiva = !vozActiva;
            document.getElementById('eVoz').textContent = vozActiva ? 'Voz activada 🔊' : 'Voz desactivada 🔇';
            document.getElementById('bVoz').textContent = vozActiva ? '🔊' : '🔇';
        }
        function hablar(texto){
            if(!vozActiva)return;
            speechSynthesis.cancel();
            let u = new SpeechSynthesisUtterance(texto);
            u.lang='es-ES';u.rate=1;speechSynthesis.speak(u);
        }
        async function enviar(){
            let i = document.getElementById('texto');
            let t = i.value.trim(); if(!t)return;
            let c = document.getElementById('chat');
            c.innerHTML += `<div class="msg tu">${t}</div>`;
            i.value='';
            let esp = document.createElement('div');
            esp.className='msg cargando hana';esp.textContent='Pensando...';
            c.appendChild(esp);c.scrollTop=c.scrollHeight;
            
            let r = await fetch('/chat',{
                method:'POST',
                headers:{'Content-Type':'application/json'},
                body:JSON.stringify({mensaje:t})
            });
            let d = await r.json();
            c.removeChild(esp);
            if(d.error){
                c.innerHTML += `<div class="msg hana" style="color:#fca5a5">⚠️ ${d.error}</div>`;
            } else {
                c.innerHTML += `<div class="msg hana">${d.respuesta}</div>`;
                hablar(d.respuesta);
            }
            c.scrollTop=c.scrollHeight;
        }
        document.getElementById('texto').addEventListener('keypress',e=>e.key==='Enter'&&enviar());
    </script>
</body>
</html>
"""

@app.route('/')
def raiz():
    return render_template_string(PAGINA_HTML, nombre=NOMBRE)

@app.route('/chat', methods=['POST'])
def conversar():
    global historial
    datos = request.get_json()
    mensaje = datos.get('mensaje', '')

    historial.append({"role": "user", "content": mensaje})
    
    if len(historial) > 12:
        historial = [historial[0]] + historial[-10:]

    try:
        cabeceras = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json"
        }
        cuerpo = {
            "model": MODELO,
            "messages": historial,
            "max_tokens": 200, # ✅ REDUCIMOS LOS TOKENS PARA QUE NO SE CORTE
            "temperature": 0.7
        }
        respuesta = requests.post(OPENROUTER_URL, headers=cabeceras, json=cuerpo, timeout=60)
        
        print("📩 Respuesta cruda:")
        print(respuesta.text)
        
        resultado = respuesta.json()
        
        if "error" in resultado:
            return jsonify({"error": f"Error: {resultado['error']['message']}"}), 500
            
        # ✅ COMPROBACIÓN DE SEGURIDAD
        contenido = resultado["choices"][0]["message"]["content"]
        if contenido is None:
            texto_respuesta = "Lo siento, no pude generar una respuesta en este momento. Inténtalo de nuevo."
        else:
            texto_respuesta = contenido.strip()
            
        historial.append({"role": "assistant", "content": texto_respuesta})
        return jsonify({"respuesta": texto_respuesta})
        
    except Exception as e:
        return jsonify({"error": f"No se pudo conectar: {str(e)}"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
