"""Gradio Space entry point for the PlastiCrete API and interactive model demo."""

import asyncio
import os

os.environ.setdefault("PLASTICRETE_TORCH_DEVICE", "cpu")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import spaces
import gradio as gr

from deployment.api.app import app
from deployment.api.schemas import MixInput
from modules.m1_prediction.model.dnn_model import DNNModel
from modules.m1_prediction.utils.schema import TARGET_COLUMNS
from modules.m1_prediction import get_preprocessor
import torch
from starlette.routing import Mount


@spaces.GPU(duration=30)
def neural_prediction(features):
    model = DNNModel.load("models/m1/dnn_model.pt")
    model.device = torch.device("cuda")
    model.model.to(model.device)
    means, _ = model.predict_mc_dropout(features)
    return means


def predict_demo(replacement):
    mix = MixInput(plastic_type="PET", replacement_pct=replacement, particle_size_mm=4,
                   wc_ratio=0.45, additive_type="fly_ash", additive_pct=10,
                   curing_temp_c=27, curing_days=28)
    preprocessor = get_preprocessor()
    means = neural_prediction(preprocessor.transform_input(mix.model_dump()))
    properties = preprocessor.inverse_transform_targets(means)[0]
    return dict(zip(TARGET_COLUMNS, properties.tolist()))


demo = gr.Interface(predict_demo, gr.Slider(0, 30, value=15, label="PET replacement (%)"),
                    gr.JSON(label="Neural network predictions"), title="PlastiCrete AI",
                    description="Explore the neural component of the PlastiCrete prediction ensemble.")


async def serve():
    # Load the ensemble before Gradio begins its short server readiness check.
    async with app.router.lifespan_context(app):
        server, _, _ = demo.launch(prevent_thread_lock=True, ssr_mode=False)
        server.router.routes.insert(0, Mount("/api", app=app))
        demo.block_thread()


if __name__ == "__main__":
    asyncio.run(serve())
