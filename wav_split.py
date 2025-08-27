
'''
Sendo brutalmente honesto, essa função foi basicamente 100% gpt.
Trabalhei em todo o resto do código, mas não sabia como dividir o arquivo wav.
Agora que o código está "pronto", tive ideias de como fazer, e talvez eu as implemente no futuro, mas certamente será menos eficiente que isso.
'''


import os
import re
import tempfile
import contextlib
import wave
from download_audio import download_audio_to_wav_16k

def split_wav_with_overlap(
    wav_path: str,
    duracao_chunk: int = 300,
    tam_overlap: int = 2,
    out_dir: str | None = None,
    allow_overwrite: bool = False,
    verbose: bool = True,
):
    """
    Divide um arquivo WAV PCM em segmentos com sobreposição e retorna a lista
    de caminhos temporários dos segmentos gerados.

    Parâmetros
    ----------
    wav_path : str
        Caminho do arquivo .wav de entrada (pode ser temporário).
    duracao_chunk : int
        Duração alvo de cada segmento (em segundos). Padrão: 120.
    tam_overlap : int
        Sobreposição entre segmentos (em segundos). Padrão: 2.
    out_dir : str | None
        Diretório para salvar os segmentos. Se None, cria um diretório temporário
        ao lado do arquivo de entrada.
    allow_overwrite : bool
        Se True, permite sobrescrever arquivos existentes. Caso contrário, exige
        confirmação explícita (lança exceção se houver conflito).
    verbose : bool
        Exibe mensagens de progresso/validação.

    Retorna
    -------
    list[str]
        Lista de caminhos dos segmentos gerados.

    Observações
    -----------
    - Suporta apenas WAV PCM (não comprimido), pois usa o módulo 'wave' da stdlib.
    - Passo entre inícios = duracao_chunk - tam_overlap (deve ser > 0).
    """

    # -------- Helpers internos (mantidos dentro da função) --------
    def _wav_info(path: str):
        with contextlib.closing(wave.open(path, "rb")) as wf:
            params = {
                "nchannels": wf.getnchannels(),
                "sampwidth": wf.getsampwidth(),
                "framerate": wf.getframerate(),
                "nframes": wf.getnframes(),
                "comptype": wf.getcomptype(),
                "compname": wf.getcompname(),
            }
        return params

    def _extract_segment(src_path: str, start_sec: float, end_sec: float, dst_path: str):
        """Extrai [start_sec, end_sec) em um novo WAV preservando parâmetros."""
        if os.path.exists(dst_path) and not allow_overwrite:
            raise FileExistsError(
                f"Arquivo já existe: {dst_path}\n"
                "Para permitir sobrescrita, chame com allow_overwrite=True."
            )
        with contextlib.closing(wave.open(src_path, "rb")) as wf:
            nch, sw, fr, total_frames, ctype, cname = (
                wf.getnchannels(),
                wf.getsampwidth(),
                wf.getframerate(),
                wf.getnframes(),
                wf.getcomptype(),
                wf.getcompname(),
            )
            if ctype not in ("NONE",):  # 'NONE' = PCM (sem compressão)
                raise ValueError("Apenas WAV PCM (sem compressão) é suportado por esta função.")

            start_frame = int(round(start_sec * fr))
            end_frame = int(round(end_sec * fr))
            start_frame = max(0, min(start_frame, total_frames))
            end_frame = max(0, min(end_frame, total_frames))
            frames_to_read = max(0, end_frame - start_frame)

            wf.setpos(start_frame)
            audio_bytes = wf.readframes(frames_to_read)

        # Escreve o novo arquivo WAV
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        with contextlib.closing(wave.open(dst_path, "wb")) as out:
            out.setnchannels(nch)
            out.setsampwidth(sw)
            out.setframerate(fr)
            out.writeframes(audio_bytes)

        return dst_path

    def _segment_name(base: str, idx: int, start_s: float, end_s: float, directory: str):
        start_ms = int(round(start_s * 1000))
        end_ms = int(round(end_s * 1000))
        return os.path.join(directory, f"{base}_seg{idx:03d}_{start_ms}-{end_ms}.wav")

    def _parse_times_from_name(path: str):
        m = re.search(r"_(\d+)-(\d+)\.wav$", os.path.basename(path))
        if not m:
            return None
        s_ms, e_ms = int(m.group(1)), int(m.group(2))
        return (s_ms / 1000.0, e_ms / 1000.0)

    def _validate_and_try_fix(paths: list[str], src_path: str):
        """Valida cada arquivo; se tiver problema óbvio (inexistente/sem frames), tenta refazer uma vez."""
        problems = []
        for p in paths:
            if not os.path.exists(p):
                problems.append(("missing", p))
                continue
            try:
                info = _wav_info(p)
                if info["nframes"] <= 0:
                    problems.append(("empty", p))
            except Exception as e:  # leitura falhou
                problems.append(("corrupt", p, str(e)))

        if not problems:
            return True, []

        # tentativa mínima de correção só para casos refazíveis (missing/empty)
        for prob in problems:
            kind = prob[0]
            pth = prob[1]
            times = _parse_times_from_name(pth)
            if times is None:
                continue  # não sabemos os tempos; não há como refazer automaticamente
            s, e = times
            if kind in ("missing", "empty"):
                if verbose:
                    print(f"[Reparando] {kind} -> {pth}")
                _extract_segment(src_path, s, e, pth)

        # revalidar uma vez
        recheck = []
        for p in paths:
            try:
                if not os.path.exists(p):
                    recheck.append(("missing", p))
                    continue
                info = _wav_info(p)
                if info["nframes"] <= 0:
                    recheck.append(("empty", p))
            except Exception as e:
                recheck.append(("corrupt", p, str(e)))

        return (len(recheck) == 0), recheck

    # ---------------- Início do fluxo principal ----------------
    if not os.path.isfile(wav_path):
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {wav_path}")
    if duracao_chunk <= 0:
        raise ValueError("duracao_chunk deve ser > 0.")
    if tam_overlap < 0:
        raise ValueError("tam_overlap não pode ser negativo.")
    step_sec = duracao_chunk - tam_overlap
    if step_sec <= 0:
        raise ValueError("duracao_chunk deve ser maior que tam_overlap (passo precisa ser > 0).")

    # Lê metadados do WAV de entrada e duração total
    with contextlib.closing(wave.open(wav_path, "rb")) as wf:
        framerate = wf.getframerate()
        total_frames = wf.getnframes()
        comptype = wf.getcomptype()
    if comptype not in ("NONE",):
        raise ValueError("Apenas WAV PCM (sem compressão) é suportado por esta função.")

    total_duration = total_frames / float(framerate)

    # Diretório de saída
    if out_dir is None:
        parent = os.path.dirname(os.path.abspath(wav_path)) or None
        out_dir = tempfile.mkdtemp(prefix="wav_segments_", dir=parent)
    else:
        os.makedirs(out_dir, exist_ok=True)

    base = os.path.splitext(os.path.basename(wav_path))[0]
    seg_paths = []

    # Geração dos segmentos
    idx = 0
    start = 0.0
    if verbose:
        print(f"[INFO] Duração: {total_duration:.3f}s | seg={duracao_chunk}s | overlap={tam_overlap}s | passo={step_sec}s")
        print(f"[INFO] Saída em: {out_dir}")

    while start < total_duration:
        end = min(start + duracao_chunk, total_duration)
        dst = _segment_name(base, idx, start, end, out_dir)
        if verbose:
            print(f"[GERANDO] seg#{idx:03d}  {start:.3f}s → {end:.3f}s  -> {os.path.basename(dst)}")
        _extract_segment(wav_path, start, end, dst)
        seg_paths.append(dst)
        idx += 1
        start += step_sec

    # Validação + reparo mínimo
    ok, remaining = _validate_and_try_fix(seg_paths, wav_path)
    if not ok:
        msgs = []
        for r in remaining:
            if len(r) == 2:
                kind, pth = r
                msgs.append(f"{kind}: {pth}")
            else:
                kind, pth, err = r
                msgs.append(f"{kind}: {pth} ({err})")
        raise RuntimeError("Falha na validação de segmentos mesmo após tentativa de correção:\n- " + "\n- ".join(msgs))

    if verbose:
        print(f"[OK] {len(seg_paths)} segmento(s) gerado(s) e validado(s).")

    return seg_paths

if __name__ == "__main__":
    url_video = "https://www.youtube.com/watch?v=z-XP7A5oClc"

    wav_path = download_audio_to_wav_16k(url_video.strip())

    caminhos = split_wav_with_overlap(wav_path)

    print(caminhos)