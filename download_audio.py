import os, tempfile, subprocess
from yt_dlp import YoutubeDL

def download_audio_to_wav_16k(youtube_url: str) -> str:
    """Baixa o bestaudio e gera um WAV mono 16 kHz em arquivo temporário.
    O áudio em WAV 16k parece ser um padrão utilizado nos modelos de transcrição, por isso precisamos fazer essa conversão.
    A função recebe a url de um vídeo e retorna o path para o áudio convertido desse vídeo.
    """
    tmpdir = tempfile.mkdtemp(prefix="yt_audio_")
    wav_path   = os.path.join(tmpdir, "audio_16k.wav") # formato final

    #print(wav_path)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(tmpdir, "audio.%(ext)s"),  
        "quiet": True,
        "noprogress": True,
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=True)
        audio_path = ydl.prepare_filename(info)
        #print(audio_path)

    #print("checando se audio_path ainda existe:" + audio_path)

    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y",
        "-i", audio_path, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", "-vn",
        wav_path
    ], check=True)

    '''
    "ffmpeg": executável que vai transcodificar para o formato que queremos.

    "-loglevel", "error": só mostra erros para não poluirmos muito os logs.

    "-y": sobrescreve saída sem perguntar.

    "-i", audio_path: enviamos o arquivo baixado como entrada.

    "-ac", "1": força mono ao invés de estéreo, já que as IA's não precisam de estéreo. Ajuda a economizar espaço.

    "-ar", "16000": força 16 kHz. É o padrão de fato em ASR (como comentamos no início da função).

    "-c:a", "pcm_s16le": codec PCM 16-bit little-endian → WAV sem perdas e de decodificação trivial para os modelos.

    "-vn": descarta qualquer trilha de vídeo (por segurança/consistência).

    wav_path: caminho do WAV final.

    check=True: se o ffmpeg retornar código ≠ 0, levanta exceção (falha visível, evita erro silencioso).
    '''

    return wav_path


'''
Os prints comentados no código foram durante um debug que eu estava tendo problemas com o caminho que eu estava passando na main
Acontece que o imbecil que está digitando isso havia colocado a variável entre aspas, assim:
with open("path_arquivo_audio", "rb")
Então estávamos procurando o arquivo "path_arquivo_audio", ao invés do conteúdo da variável
'''