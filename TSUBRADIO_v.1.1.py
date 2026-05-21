#!/usr/bin/env python3
# ============================================
# TSUBRAUDIO v1.1
# ============================================
# Sistema de Transcrição e Conversão de Áudio
# Idiomas: 🇺🇸 Inglês | 🇯🇵 Japonês | 🇧🇷 Português
# ============================================

import os
import sys
import asyncio
import subprocess
import json
from pathlib import Path
from datetime import datetime
import time

# ============================================
# CONFIGURAÇÕES INICIAIS
# ============================================

CONFIG_FILE = Path.home() / ".tsubraudio_config.json"

def carregar_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {
        'en': 'en-US-JennyNeural',
        'ja': 'ja-JP-NanamiNeural',
        'pt': 'pt-BR-FranciscaNeural',
        'pausa': 500
    }

def salvar_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

# ============================================
# INSTALAÇÃO DE BIBLIOTECAS
# ============================================

def instalar_bibliotecas():
    bibliotecas = ['edge-tts', 'pydub', 'gtts', 'openai-whisper', 'yt-dlp']
    for lib in bibliotecas:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', lib])
    print("✅ Bibliotecas instaladas!")

def verificar_ffmpeg():
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True)
        return True
    except FileNotFoundError:
        print("⚠️ ffmpeg não encontrado! Instalando...")
        subprocess.run(['sudo', 'apt', 'install', '-y', 'ffmpeg'])
        return True

try:
    from pydub import AudioSegment
    import edge_tts
except ImportError:
    print("⚠️ Instalando bibliotecas necessárias...")
    instalar_bibliotecas()
    from pydub import AudioSegment
    import edge_tts

# ============================================
# FUNÇÕES DE INTERFACE
# ============================================

def limpar_tela():
    os.system('clear' if os.name == 'posix' else 'cls')

def exibir_logo():
    logo = """
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║                    🎧  T S U B R A U D I O                       ║
║                                                                  ║
║              Transcrição e Conversão de Áudio Multilíngue        ║
║                                                                  ║
║                🇺🇸 Inglês  |  🇯🇵 Japonês  |  🇧🇷 Português         ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(logo)

def log(mensagem):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {mensagem}")

# ============================================
# FUNÇÃO: CONVERSÃO TXT → MP3
# ============================================

async def converter_audio(arquivo_txt, vozes, pausa=500):
    log(f"📖 Lendo arquivo: {arquivo_txt}")
    
    with open(arquivo_txt, 'r', encoding='utf-8') as f:
        linhas = f.readlines()
    
    for i, linha in enumerate(linhas):
        if '1.' in linha or 'LESSON' in linha:
            linhas = linhas[i:]
            break
    
    audio_final = AudioSegment.empty()
    contador = 0
    total = 0
    
    for linha in linhas:
        linha = linha.strip()
        if linha and not linha.startswith('==') and not linha.startswith('---'):
            total += 1
    
    log(f"🔄 Processando {total} linhas...")
    
    for linha in linhas:
        linha = linha.strip()
        if not linha or linha.startswith('==') or linha.startswith('---'):
            continue
        
        if any(c in linha for c in 'áéíóúãõçâêôà'):
            voz = vozes['pt']
            emoji = "🇧🇷"
        elif any('\u3040' <= c <= '\u30FF' for c in linha):
            voz = vozes['ja']
            emoji = "🇯🇵"
        else:
            voz = vozes['en']
            emoji = "🇺🇸"
        
        contador += 1
        print(f"   [{contador}/{total}] {emoji} {linha[:50]}...")
        
        try:
            temp_audio = f"temp_{contador}.mp3"
            communicate = edge_tts.Communicate(linha, voz)
            await communicate.save(temp_audio)
            
            if os.path.exists(temp_audio) and os.path.getsize(temp_audio) > 1000:
                audio_final += AudioSegment.from_mp3(temp_audio)
                audio_final += AudioSegment.silent(duration=pausa)
                os.remove(temp_audio)
            
            await asyncio.sleep(0.3)
        except Exception as e:
            log(f"⚠️ Falha: {linha[:40]}...")
    
    if audio_final.duration_seconds > 0:
        nome_base = Path(arquivo_txt).stem
        arquivo_mp3 = f"{nome_base}_audio.mp3"
        audio_final.export(arquivo_mp3, format="mp3")
        return arquivo_mp3
    return None

# ============================================
# FUNÇÃO: TRANSCRIÇÃO (WHISPER)
# ============================================

def transcrever_audio(arquivo_audio, modelo='base'):
    try:
        import whisper
    except ImportError:
        log("⚠️ Instalando Whisper...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openai-whisper'])
        import whisper
    
    log(f"🎤 Carregando modelo {modelo}...")
    modelo_whisper = whisper.load_model(modelo)
    
    log("🎤 Transcrevendo áudio... (pode levar alguns minutos)")
    resultado = modelo_whisper.transcribe(arquivo_audio, language='pt')
    
    nome_base = Path(arquivo_audio).stem
    arquivo_txt = f"{nome_base}_transcricao.txt"
    
    with open(arquivo_txt, 'w', encoding='utf-8') as f:
        f.write(f"TRANSCRIÇÃO: {arquivo_audio}\n")
        f.write(f"MODELO: {modelo}\n")
        f.write("=" * 50 + "\n\n")
        f.write(resultado['text'])
    
    log(f"✅ Transcrição salva: {arquivo_txt}")
    return arquivo_txt

# ============================================
# FUNÇÃO: BAIXAR YOUTUBE
# ============================================

def baixar_youtube(url):
    log(f"📥 Baixando áudio de: {url}")
    
    try:
        import yt_dlp
    except ImportError:
        log("⚠️ Instalando yt-dlp...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'yt-dlp'])
        import yt_dlp
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'outtmpl': '%(title)s.%(ext)s',
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        arquivo_mp3 = f"{info['title']}.mp3"
        log(f"✅ Download concluído: {arquivo_mp3}")
        return arquivo_mp3

# ============================================
# FUNÇÃO: GERAR MODELO
# ============================================

def gerar_modelo():
    modelo = """# TSUBRAUDIO - FRASES MODELO
==================================================

1. Can you explain what happened at home?
いえでなにがおこったかせつめいできますか？
Você pode explicar o que aconteceu em casa?

==================================================
Formato: Inglês / Japonês / Português
==================================================
"""
    with open('modelo_tsubraudio.txt', 'w', encoding='utf-8') as f:
        f.write(modelo)
    log("✅ modelo_tsubraudio.txt criado!")
    return 'modelo_tsubraudio.txt'

# ============================================
# FUNÇÃO: DOWNLOAD UNIVERSAL
# ============================================

def fazer_download(arquivo):
    """Tenta baixar o arquivo por diferentes métodos"""
    if not os.path.exists(arquivo):
        log(f"❌ Arquivo não encontrado: {arquivo}")
        return False
    
    caminho_absoluto = os.path.abspath(arquivo)
    log(f"📁 Arquivo: {caminho_absoluto}")
    
    # Método 1: Google Colab
    try:
        from google.colab import files
        files.download(arquivo)
        log("✅ Download via Colab realizado!")
        return True
    except ImportError:
        pass
    
    # Método 2: Ubuntu (abrir pasta)
    try:
        subprocess.run(['xdg-open', os.path.dirname(caminho_absoluto)], check=True)
        log(f"✅ Pasta aberta! Arquivo: {os.path.basename(arquivo)}")
        return True
    except:
        pass
    
    # Método 3: Mostrar caminho
    print(f"\n📌 Arquivo salvo em:\n   {caminho_absoluto}")
    print("   Você pode copiar este arquivo manualmente.")
    return True

# ============================================
# OPÇÕES DO MENU
# ============================================

async def opcao_converter():
    print("\n📁 Digite o caminho do arquivo .txt:")
    arquivo = input("👉 ").strip()
    
    if not arquivo or not os.path.exists(arquivo):
        print("❌ Arquivo não encontrado!")
        return
    
    config = carregar_config()
    vozes = {'en': config['en'], 'ja': config['ja'], 'pt': config['pt']}
    pausa = config.get('pausa', 500)
    
    resultado = await converter_audio(arquivo, vozes, pausa)
    
    if resultado:
        log(f"✅ Áudio gerado: {resultado}")
        fazer_download(resultado)
    else:
        log("❌ Falha na conversão")

def opcao_transcrever():
    print("\n📁 Digite o caminho do arquivo de áudio/vídeo:")
    arquivo = input("👉 ").strip()
    
    if not arquivo or not os.path.exists(arquivo):
        print("❌ Arquivo não encontrado!")
        return
    
    print("\n🤖 Modelo do Whisper:")
    print("   1 - tiny (rápido)")
    print("   2 - base (recomendado)")
    print("   3 - small (preciso)")
    op = input("Escolha (1-3): ").strip()
    modelos = {'1': 'tiny', '2': 'base', '3': 'small'}
    modelo = modelos.get(op, 'base')
    
    resultado = transcrever_audio(arquivo, modelo)
    log(f"✅ Transcrição salva: {resultado}")
    
    # Download do arquivo gerado
    fazer_download(resultado)

def opcao_youtube():
    print("\n🔗 Cole a URL do YouTube:")
    url = input("👉 ").strip()
    
    if not url:
        print("❌ URL não fornecida!")
        return
    
    resultado = baixar_youtube(url)
    log(f"✅ Áudio baixado: {resultado}")
    
    trans = input("\n👉 Deseja transcrever? (s/n): ").strip().lower()
    if trans == 's':
        resultado2 = transcrever_audio(resultado, 'base')
        log(f"✅ Transcrição: {resultado2}")
        fazer_download(resultado2)
    else:
        fazer_download(resultado)

def opcao_modelo():
    resultado = gerar_modelo()
    fazer_download(resultado)

def opcao_config():
    print("\n🎤 Configurar vozes em desenvolvimento...")
    print("Por enquanto, use as vozes padrão:")
    print("   🇺🇸 Jenny (Inglês)")
    print("   🇯🇵 Nanami (Japonês)")
    print("   🇧🇷 Francisca (Português)")

def opcao_instalar():
    verificar_ffmpeg()
    instalar_bibliotecas()

# ============================================
# MENU PRINCIPAL
# ============================================

def mostrar_menu():
    exibir_logo()
    print("\n" + "=" * 60)
    print("                      MENU PRINCIPAL")
    print("=" * 60)
    print("""
    📌 ESCOLHA UMA OPÇÃO:

       1 - 🔧 Instalar dependências
       2 - 🎧 Converter TXT → MP3
       3 - 🎙️ Transcrever áudio/vídeo → TXT
       4 - 📥 Baixar áudio do YouTube
       5 - 📄 Gerar arquivo modelo (.txt)
       6 - ⚙️ Configurar vozes
       0 - 🚪 Sair

""")
    print("=" * 60)

def main():
    verificar_ffmpeg()
    
    while True:
        mostrar_menu()
        opcao = input("👉 Digite sua opção: ").strip()
        
        if opcao == '1':
            opcao_instalar()
            input("\n👉 Pressione ENTER para continuar...")
        
        elif opcao == '2':
            asyncio.run(opcao_converter())
            input("\n👉 Pressione ENTER para continuar...")
        
        elif opcao == '3':
            opcao_transcrever()
            input("\n👉 Pressione ENTER para continuar...")
        
        elif opcao == '4':
            opcao_youtube()
            input("\n👉 Pressione ENTER para continuar...")
        
        elif opcao == '5':
            opcao_modelo()
            input("\n👉 Pressione ENTER para continuar...")
        
        elif opcao == '6':
            opcao_config()
            input("\n👉 Pressione ENTER para continuar...")
        
        elif opcao == '0':
            print("\n👋 Obrigado por usar o TSUBRAUDIO! Bons estudos!")
            break
        
        else:
            print("\n❌ Opção inválida!")
            time.sleep(1)

# ============================================
# EXECUTAR
# ============================================

if __name__ == "__main__":
    main()