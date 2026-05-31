from pathlib import Path
import os
import gradio as gr
import edge_tts
import pandas as pd
from edge_tts.typing import Voice

VOICES: list[Voice] | None = None

# Voice 表格列定义（用于查询页）
VOICE_TABLE_HEADERS = ["ShortName", "FriendlyName", "Locale", "Gender"]


async def list_voices():
    voices = await edge_tts.list_voices()
    global VOICES
    VOICES = voices
    short_names = [v.get("ShortName", "") for v in voices]
    return gr.Dropdown(choices=short_names, value=short_names[0] if short_names else None)


def get_voices_df() -> pd.DataFrame:
    if not VOICES:
        return pd.DataFrame(columns=VOICE_TABLE_HEADERS)
    rows = [
        {
            "ShortName": v.get("ShortName", ""),
            "FriendlyName": v.get("FriendlyName", ""),
            "Locale": v.get("Locale", ""),
            "Gender": v.get("Gender", ""),
        }
        for v in VOICES
    ]
    return pd.DataFrame(rows)


def filter_voices(keyword: str) -> pd.DataFrame:
    df = get_voices_df()
    if not keyword or not keyword.strip():
        return df
    kw = keyword.strip().lower()
    mask = (
        df["ShortName"].str.lower().str.contains(kw, na=False)
        | df["FriendlyName"].str.lower().str.contains(kw, na=False)
        | df["Locale"].str.lower().str.contains(kw, na=False)
        | df["Gender"].str.lower().str.contains(kw, na=False)
    )
    return df[mask]


async def generate_audio(text, voice, output_path):
    if VOICES is None:
        raise ValueError("Voices not loaded. Please wait for voices to load.")
    voice_obj = next((v for v in VOICES if v.get("ShortName") == voice), None)
    if voice_obj is None:
        raise ValueError(f"Voice '{voice}' not found.")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    tts = edge_tts.Communicate(text, voice_obj["ShortName"])
    await tts.save(output_path)
    return output_path


def load_excel(file_obj):
    if file_obj is None:
        return pd.DataFrame(columns=["Text", "Voice", "Output Path"]), "未选择文件。"
    try:
        if isinstance(file_obj, str):
            file_path = file_obj
        elif isinstance(file_obj, dict):
            file_path = file_obj.get("path") or file_obj.get("name", "")
        else:
            file_path = getattr(file_obj, "path", None) or getattr(file_obj, "name", str(file_obj))

        df = pd.read_excel(file_path, dtype=str)
        df.columns = [c.strip() for c in df.columns]
        for col in ["Text", "Voice", "Output Path"]:
            if col not in df.columns:
                df[col] = ""
        df = df[["Text", "Voice", "Output Path"]].fillna("")
        return df, f"已加载 {len(df)} 行。"
    except Exception as e:
        return pd.DataFrame(columns=["Text", "Voice", "Output Path"]), f"加载失败: {e}"


def on_select_row(evt: gr.SelectData, df: pd.DataFrame):
    if df is None or df.empty:
        return gr.update(), gr.update(), gr.update(), gr.update(), -1
    row_idx = evt.index[0]
    if row_idx >= len(df):
        return gr.update(), gr.update(), gr.update(), gr.update(), -1
    row = df.iloc[row_idx]
    text = str(row.get("Text", ""))
    voice_raw = str(row.get("Voice", ""))
    out = str(row.get("Output Path", ""))
    audio_value = out if out and os.path.isfile(out) else None
    return text, gr.update(value=voice_raw), out, gr.update(value=audio_value), row_idx


def update_selected_row(df: pd.DataFrame, row_idx: int, text: str, voice: str, out: str) -> pd.DataFrame:
    if df is None or df.empty or row_idx < 0 or row_idx >= len(df):
        return df
    df = df.copy()
    df.at[row_idx, "Text"] = text
    df.at[row_idx, "Voice"] = voice
    df.at[row_idx, "Output Path"] = out
    return df


async def batch_generate(df: pd.DataFrame, overwrite_mode: str):
    if df is None or df.empty:
        return "表格中没有数据。"
    if VOICES is None:
        return "语音列表未加载，请等待页面初始化完成。"
    overwrite = overwrite_mode == "覆盖已有文件"
    logs: list[str] = []
    for idx, (_, row) in enumerate(df.iterrows()):
        text = str(row.get("Text", "")).strip()
        voice_raw = str(row.get("Voice", "")).strip()
        out_path = str(row.get("Output Path", "")).strip()
        label = f"第 {idx + 1} 行"
        if not text or not voice_raw or not out_path:
            logs.append(f"{label}: 跳过（数据缺失）")
            continue
        if not overwrite and os.path.exists(out_path):
            logs.append(f"{label}: 跳过（文件已存在）→ {out_path}")
            continue
        try:
            voice_obj = next((v for v in VOICES if v.get("ShortName") == voice_raw), None)
            if voice_obj is None:
                logs.append(f"{label}: 失败（未找到语音: {voice_raw}）")
                continue
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            tts = edge_tts.Communicate(text, voice_obj["ShortName"])
            await tts.save(out_path)
            logs.append(f"{label}: 完成 → {out_path}")
        except Exception as e:
            logs.append(f"{label}: 错误 - {e}")
    return "\n".join(logs)


with gr.Blocks() as demo:
    selected_row_idx = gr.State(-1)

    with gr.Tabs():
        # ══════════════════════════════════════════════════════
        # Tab 1: TTS 生成
        # ══════════════════════════════════════════════════════
        with gr.Tab("TTS 生成"):
            # ── 单条生成 ──────────────────────────────────────
            text_input = gr.Textbox(label="Text to synthesize", lines=4)
            dropdown_voices = gr.Dropdown(choices=[], label="Voice (ShortName)", interactive=True)
            output_path = gr.Textbox(label="Output path", value="output.mp3")
            with gr.Row():
                generate_button = gr.Button("Generate Audio")
                update_row_button = gr.Button("更新选中行")
            output_audio = gr.Audio(label="Output Audio", interactive=False)

            # ── Excel 导入 ────────────────────────────────────
            gr.Markdown("---")
            with gr.Row():
                excel_file = gr.File(label="导入 Excel (.xlsx)", file_types=[".xlsx"], scale=3)
                load_status = gr.Textbox(label="加载状态", interactive=False, scale=2)
            load_button = gr.Button("加载 Excel")

            # ── 批量列表 ──────────────────────────────────────
            data_frame = gr.DataFrame(
                headers=["Text", "Voice", "Output Path"],
                datatype=["str", "str", "str"],
                interactive=False,
                label="批量列表（点击行可填入上方表单）",
            )

            # ── 批量生成 ──────────────────────────────────────
            with gr.Row():
                batch_mode = gr.Radio(
                    choices=["跳过已有文件", "覆盖已有文件"],
                    value="跳过已有文件",
                    label="批量生成模式",
                )
                batch_button = gr.Button("批量生成", variant="primary")
            batch_log = gr.Textbox(label="批量日志", lines=10, interactive=False)

        # ══════════════════════════════════════════════════════
        # Tab 2: Voice 查询
        # ══════════════════════════════════════════════════════
        with gr.Tab("Voice 查询"):
            with gr.Row():
                voice_search = gr.Textbox(
                    label="搜索（ShortName / FriendlyName / Locale / Gender）",
                    placeholder="输入关键词过滤，留空显示全部",
                    scale=4,
                )
                voice_search_btn = gr.Button("搜索", scale=1)
            voice_table = gr.DataFrame(
                headers=VOICE_TABLE_HEADERS,
                datatype=["str", "str", "str", "str"],
                interactive=False,
                label="Voice 列表",
            )

    # ── 事件绑定 ──────────────────────────────────────────────
    generate_button.click(
        generate_audio,
        inputs=[text_input, dropdown_voices, output_path],
        outputs=[output_audio],
    )

    load_button.click(
        load_excel,
        inputs=[excel_file],
        outputs=[data_frame, load_status],
    )

    data_frame.select(
        on_select_row,
        inputs=[data_frame],
        outputs=[text_input, dropdown_voices, output_path, output_audio, selected_row_idx],
    )

    update_row_button.click(
        update_selected_row,
        inputs=[data_frame, selected_row_idx, text_input, dropdown_voices, output_path],
        outputs=[data_frame],
    )

    batch_button.click(
        batch_generate,
        inputs=[data_frame, batch_mode],
        outputs=[batch_log],
    )

    voice_search_btn.click(
        filter_voices,
        inputs=[voice_search],
        outputs=[voice_table],
    )
    voice_search.submit(
        filter_voices,
        inputs=[voice_search],
        outputs=[voice_table],
    )

    async def on_load():
        dropdown = await list_voices()
        voices_df = get_voices_df()
        return dropdown, voices_df

    demo.load(on_load, outputs=[dropdown_voices, voice_table])

demo.queue().launch()
