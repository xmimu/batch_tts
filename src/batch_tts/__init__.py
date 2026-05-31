from pathlib import Path
import gradio as gr
import edge_tts
from edge_tts.typing import Voice

VOICES: list[Voice] | None = None


async def list_voices():
    voices = await edge_tts.list_voices()
    global VOICES
    VOICES = voices
    ls = [voice.get("FriendlyName", "") for voice in voices]
    return gr.Dropdown(choices=ls, value=ls[0] if ls else None)


async def generate_audio(text, voice, output_path):
    if VOICES is None:
        raise ValueError("Voices not loaded. Please load voices before generating audio.")
    voice = next((v for v in VOICES if v.get("FriendlyName") == voice), None)
    if voice is None:
        raise ValueError(f"Voice '{voice}' not found in loaded voices.")
    tts = edge_tts.Communicate(text, voice["ShortName"])
    await tts.save(output_path)
    return output_path


with gr.Blocks() as demo:
    text_input = gr.Textbox(label="Text to synthesize", lines=4)

    dropdown_voices = gr.Dropdown(choices=[], label="Voices", interactive=True)
    output_path = gr.Textbox(label="Output path", value=str(Path("output.mp3")))
    generate_button = gr.Button("Generate Audio")
    output_audio = gr.Audio(label="Output Audio", interactive=False)

    data_frame = gr.DataFrame(
        headers=["Text", "Voice", "Output Path"],
        datatype=["str", "str", "str"],
        interactive=False,
    )

    generate_button.click(
        generate_audio,
        inputs=[text_input, dropdown_voices, output_path],
        outputs=[output_audio],
    )



    demo.load(list_voices, outputs=[dropdown_voices])

demo.queue().launch()
