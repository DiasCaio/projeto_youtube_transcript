from wav_split import split_wav_with_overlap
from download_audio import download_audio_to_wav_16k
from huggingface_hub import InferenceClient
from dotenv import load_dotenv

load_dotenv()

tamanho_overlap = 2
tamanho_chunk = 300

client = InferenceClient()

url_video = input("Digite a URL do vídeo do YouTube que deseja transcrever: ")
print("Iniciando a transcrição...")

wav_path = download_audio_to_wav_16k(url_video.strip())

chunks_wav = split_wav_with_overlap(wav_path, tam_overlap=tamanho_overlap, duracao_chunk=tamanho_chunk)

lista_pedacos = []

texto_completo = ""

for chunk in chunks_wav:
    output = client.automatic_speech_recognition(chunk, model="openai/whisper-large-v3")
    for pedaco in output["chunks"]:
        lista_pedacos.append({"texto": pedaco["text"], "inicio": pedaco["timestamp"][0], "fim": pedaco["timestamp"][1]})
        texto_completo += pedaco["text"] + " "



salvar_arquivo = input("Deseja salvar a transcrição em um arquivo? (s/n) ")

if salvar_arquivo.lower() == "s" or salvar_arquivo.lower() == "sim":
    
    modo_arquivo = input("Digite o modo de arquivo (texto/legenda): ")
    nome_arquivo = input("Digite o nome do arquivo (sem extensão): ")

    if modo_arquivo.lower() == "texto":
        with open(f"{nome_arquivo}.txt", "w", encoding="utf-8") as f:
            f.write(texto_completo)
            
    if modo_arquivo.lower() == "legenda":
        with open(f"{nome_arquivo}.srt", "w", encoding="utf-8") as f:
            if len(chunks_wav) >= 1:
                for i, pedaco in enumerate(lista_pedacos):
                    if i > 0:
                        if pedaco['inicio'] < lista_pedacos[i - 1]['fim']:
                            duracao_chunk = pedaco['fim'] - pedaco['inicio']
                            if pedaco['inicio'] == 0.0:
                                pedaco['inicio'] = lista_pedacos[i - 1]['fim'] - tamanho_overlap
                                pedaco['fim'] = pedaco['inicio'] + duracao_chunk
                                if duracao_chunk < tamanho_overlap:
                                    continue
                            pedaco['inicio'] = lista_pedacos[i - 1]['fim']
                            pedaco['fim'] = pedaco['inicio'] + duracao_chunk

                    f.write(f"{i + 1}\n")
                    f.write(f"{(pedaco['inicio'])} --> {(pedaco['fim'])}\n")
                    f.write(f"{pedaco['texto']}\n\n")
    else:
        print("A transcrição não será salva, mas será exibida logo: \n")
        print(texto_completo)