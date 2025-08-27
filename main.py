'''
Estamos usando a Inference API do Hugging Face para não precisarmos gastar nosso próprio poder computacional.
Lembre-se que a Inference API tem custos, por mais que tenhamos o free trial.
Esse programa é apenas um projeto simples de portfólio, mas pode ser expandido para usos mais sérios no futuro.
Faça as alterações que desejar e me perdoe pelos possíveis erros e crimes contra a computação que esse código pode ter infringido.
Sei que o código ainda tem problemas com alguns vídeos do youtube (como playlists), mas a ideia era ser um projeto simples.
Talvez no futuro eu possa implementar a possibilidade de aceitar vários links de uma vez, trabalhar com playlists, etc...
'''


from download_audio import download_audio_to_wav_16k
from huggingface_hub import InferenceClient
from dotenv import load_dotenv

load_dotenv()

client = InferenceClient(
    provider="fal-ai"
)

url_video = input("Digite a URL do vídeo do YouTube que deseja transcrever: ")
print("Iniciando a transcrição...")

wav_path = download_audio_to_wav_16k(url_video.strip())

output = client.automatic_speech_recognition(wav_path, model="openai/whisper-large-v3")

lista_pedacos = []

for pedaco in output["chunks"]:
    lista_pedacos.append({"texto": pedaco["text"], "inicio": pedaco["timestamp"][0], "fim": pedaco["timestamp"][1]})


salvar_arquivo = input("Deseja salvar a transcrição em um arquivo? (s/n) ")

if salvar_arquivo.lower() == "s" or salvar_arquivo.lower() == "sim":
    modo_arquivo = input("Digite o modo de arquivo (texto/legenda): ")
    nome_arquivo = input("Digite o nome do arquivo (sem extensão): ")
    if modo_arquivo.lower() == "texto":
        with open(f"{nome_arquivo}.txt", "w", encoding="utf-8") as f:
            f.write(output["text"])
    if modo_arquivo.lower() == "legenda":
        with open(f"{nome_arquivo}.srt", "w", encoding="utf-8") as f:
            for i, pedaco in enumerate(lista_pedacos):
                f.write(f"{i + 1}\n")
                f.write(f"{(pedaco['inicio'])} --> {(pedaco['fim'])}\n")
                f.write(f"{pedaco['texto']}\n\n")
else:
    print("A transcrição não será salva, mas será exibida logo: \n")
    print(output["text"])