# YouTube Transcriber – Projeto Pessoal de Portfólio

Este é um projeto **pessoal e experimental**, desenvolvido com base no meu nível atual de conhecimento.  
A ideia foi criar uma ferramenta simples de **transcrição automática de vídeos do YouTube** utilizando um **Inference Provider do Hugging Face** para rodar o modelo Whisper, sem precisar consumir meu próprio poder computacional.

> ⚠️ **Aviso:** A Inference API tem custos, por mais que tenhamos o *free trial*.  
Este código é apenas um protótipo de portfólio, mas pode futuramente ser expandido para usos mais sérios.

---

## Motivação e Observações

- Estamos usando o **Inference Provider** para não precisarmos rodar o modelo localmente.  
- Essa API tem custos — o que limita a quantidade de testes que consigo fazer.  
- Descobri que o modelo não funciona bem com vídeos grandes. Para resolver isso, **dividi o áudio em pedaços (chunks)**, mas isso aumenta consideravelmente os custos por requisições.  
- A ideia é simples e funcional, mas ainda apresenta alguns problemas, como **repetições de palavras** e **tratamento imperfeito de playlists**.  
- Futuramente, posso implementar:
  - Suporte a vários links de uma vez.  
  - Tratamento nativo de playlists (o processo é simples, temos apenas que extrair o que é interessante da url, mas é algo para o futuro).  
  - Estratégias melhores de *chunking* para reduzir custos.  

---

## Funcionamento do Código

O fluxo principal funciona da seguinte forma:

1. **Download do áudio:**  
   A função `download_audio_to_wav_16k` baixa o áudio do vídeo em sua melhor qualidade e converte para **WAV mono 16 kHz** (padrão usado em ASR).

2. **Divisão em pedaços (chunking):**  
   O arquivo WAV é dividido em segmentos menores pela função `split_wav_with_overlap`.  
   - Cada pedaço tem duração de ~300 segundos.  
   - Há uma sobreposição (*overlap*) de 2 segundos para evitar perda de palavras.  
   - Cada pedaço é salvo temporariamente e validado.

3. **Envio para a API:**  
   Cada pedaço de áudio é enviado ao modelo via:
   ```python
   output = client.automatic_speech_recognition(chunk, model="openai/whisper-large-v3")
   ```
   O retorno (`output`) contém:
   - `text`: a transcrição inteira do pedaço.  
   - `chunks`: lista de trechos com texto e timestamps.  

4. **Construção da transcrição final:**  
   Como cada pedaço reinicia os timestamps em `0`, é necessário **ajustar os tempos** com base no fim do pedaço anterior.  
   Esse ajuste é feito no momento de salvar o arquivo `.srt`.

---

## Arquivos do Projeto

- **`main.py`** → Script principal. Faz o fluxo: download → chunking → envio para API → concatenação dos resultados. Também salva a saída em `.txt` ou `.srt`.  
- **`download_audio.py`** → Responsável por baixar o áudio do YouTube e convertê-lo em WAV 16k. Usa `yt_dlp` e `ffmpeg`.  
- **`wav_split.py`** → Divide o áudio em pedaços com sobreposição. Função originalmente gerada por IA e adaptada para este projeto.  

---

## Considerações Finais

- O código **ainda não é ideal**:  
  - Há repetições de palavras devido ao *overlap*.  
  - Os custos com a API aumentam por causa da divisão em chunks.  
- Apesar disso, ele cumpre o objetivo de ser um **projeto simples de portfólio**.  
- Conforme eu for adquirindo mais conhecimento, pretendo revisitar e melhorar essa implementação.  

---

## Como Executar

1. Crie um ambiente virtual e instale as dependências:
   ```bash
   pip install yt_dlp ffmpeg-python huggingface_hub python-dotenv
   ```
   > ⚠️ Também é necessário ter o `ffmpeg` instalado no sistema.

2. Configure sua chave da Hugging Face em um arquivo `.env`:
   ```
   HF_TOKEN=seu_token_aqui
   ```

3. Execute o script principal:
   ```bash
   python main.py
   ```

4. Informe a URL do vídeo e escolha se deseja salvar a transcrição em texto simples (`.txt`) ou legenda (`.srt`).  

---

🔹 **Resumo:** Este é um projeto pessoal e didático, feito com foco em aprendizado.  
O código pode (e deve) ser melhorado, mas já demonstra o fluxo básico de **download → processamento → transcrição automática de vídeos do YouTube**.
