"""Servicio de consultas AEGIS en Modal: clase con el modelo CARGADO (se carga una vez por contenedor y se reutiliza ~5 min; sin consultas no cuesta nada).
Lee el modelo fusionado del volumen aegis-qwen3q en /out/<salida>/final. Desplegar:  .venv/bin/modal deploy colab/modal_servicio.py     Apagar:  .venv/bin/modal app stop aegis-consulta
Privacidad: el TEXTO de la consulta viaja a Modal. Para que no salga de tu equipo, usar AEGIS_EMBEDDING=local."""
import modal

imagen = modal.Image.debian_slim(python_version="3.12").pip_install("torch", "transformers", "sentence-transformers", "numpy", "accelerate")
app = modal.App("aegis-consulta", image=imagen); vol = modal.Volume.from_name("aegis-qwen3q")

@app.cls(gpu="A10G", volumes={"/out": vol}, scaledown_window=300, timeout=15 * 60)
class Consultor:
    @modal.enter()
    def iniciar(self):
        self.modelos = {}
    def _modelo(self, salida: str):
        if salida not in self.modelos:
            import torch
            from sentence_transformers import SentenceTransformer
            m = SentenceTransformer(f"/out/{salida}/final", device="cuda", model_kwargs={"torch_dtype": torch.bfloat16}); m.max_seq_length = 160; self.modelos[salida] = m
        return self.modelos[salida]
    @modal.method()
    def embeber(self, salida: str, textos: list[str], instruccion: str):
        m = self._modelo(salida)
        return m.encode([instruccion + t for t in textos[:64]], batch_size=16, normalize_embeddings=True, show_progress_bar=False).astype("float32").tolist()
