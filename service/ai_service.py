import logging

import aiohttp
import base64
from typing import List, Dict, Optional

from markdown import Markdown

from model import RecognitionTaskModel
from model.recognition_task_model import AnalysisModel
from settings import DBSettings


class BaseAPIHandler:
    async def send_message(
        self,
        prompt: str,
        image_path: Optional[str] = None,
        model: str = "gpt-4.1",
        max_tokens: int = 2000,
        keep_history: bool = False
    ) -> str:
        raise NotImplementedError


class OpenAIVisionAPIHandler(BaseAPIHandler):
    def __init__(self):
        self.api_token = DBSettings().CHATGPT_TOKEN
        self.api_base = DBSettings().CHATGPT_BASE_URL
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_token}"
        }
        self.message_history: List[Dict] = []

    def _encode_image(self, image_path: str) -> str:
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")

    def _create_message(self, prompt: str, image_path: Optional[str]) -> Dict:
        content = [{"type": "text", "text": prompt}]
        if image_path:
            base64_image = self._encode_image(image_path)
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
            })
        return {"role": "user", "content": content}

    async def send_message(
        self,
        prompt: str,
        image_path: Optional[str] = None,
        model: str = "gpt-4.1",
        max_tokens: int = 2000,
        keep_history: bool = False
    ) -> str:
        new_message = self._create_message(prompt, image_path)
        if not keep_history:
            self.message_history.clear()
        self.message_history.append(new_message)

        payload = {
            "model": model,
            "messages": self.message_history,
            "max_tokens": max_tokens
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.api_base,
                json=payload,
                headers=self.headers
            ) as response:
                data = await response.json()

        assistant_response = data['choices'][0]['message']['content']
        self.message_history.append({"role": "assistant", "content": assistant_response})
        return assistant_response


class BVKGPTAPIHandler(BaseAPIHandler):
    def __init__(self):
        self.api_token = DBSettings().BVKGPT_TOKEN
        self.api_base = DBSettings().BVKGPT_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }
        self.message_history: List[Dict] = []

    async def send_message(
        self,
        prompt: str,
        image_path: Optional[str] = None,
        model: str = "mistral-nemo:latest",
        max_tokens: int = 2000,
        keep_history: bool = False
    ) -> str:
        file_ids = []
        current_files = []

        # Обработка изображения
        if image_path:
            file_id = await self.upload_image(image_path)
            if file_id:
                current_files.append({"type": "file", "id": file_id})
            # Сброс истории при наличии изображения
            self.message_history = []
            keep_history = False

        # Управление историей
        if not keep_history:
            self.message_history.clear()

        # Добавление пользовательского сообщения
        user_message = {"role": "user", "content": prompt}
        if current_files:
            user_message["files"] = current_files
        self.message_history.append(user_message)

        # Формирование запроса
        payload = {
            "model": model,
            "messages": [{"role": msg["role"], "content": msg["content"]} for msg in self.message_history],
            "files": [f for msg in self.message_history if "files" in msg for f in msg["files"]],
            "max_tokens": max_tokens
        }

        # Отправка запроса
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.api_base}/api/chat/completions",
                json=payload,
                headers=self.headers
            ) as response:
                if response.status != 200:
                    logging.error(f"Request failed: {response.status} - {await response.text()}")
                    return ""
                data = await response.json()
                response_text = data.get('choices', [{}])[0].get('message', {}).get('content', "")

        self.message_history.append({
            "role": "assistant",
            "content": response_text
        })

        return response_text


class AIController:
    def __init__(self):
        self.openai_handler = OpenAIVisionAPIHandler()
        self.bvkgpt_handler = BVKGPTAPIHandler()

    async def run_interaction(
        self,
        prompt: str,
        image_path: Optional[str] = None,
        keep_history: bool = False,
        model: str = "gpt-4.1"
    ) -> str:
        if model.startswith("gpt"):
            handler = self.openai_handler
        else:
            handler = self.bvkgpt_handler
        return await handler.send_message(
            prompt=prompt,
            image_path=image_path,
            model=model,
            max_tokens=2000,
            keep_history=keep_history
        )

async def process_text(slide_texts, custom_prompt=None, model=AnalysisModel.CHATGPT):
    controller = AIController()

    prompt = "Привет, твоя задача подробно законспектировать презентацию, написать рекомендации по ее улучшению. Далее я буду писать по 1му тексту каждого слайда с его номером."
    for i, text in enumerate(slide_texts):
        prompt += f"\nСлайд {i+1}:\nf{slide_texts}"

    prompt += "\nОтлично! Теперь напиши 4 блока каждый из который начинается на AMNx и заканчивается на AMNENDx где x номер блока. Блоки: теги #, краткая анотация и описание, структура презентации и ключевые идеи, идеи по улучшению презентации (оформление текст картинки).\n"

    if custom_prompt is not None and custom_prompt != "":
        prompt += "Учти пожелания пользователя: " + custom_prompt

    response = await controller.run_interaction(
        prompt=prompt,
        image_path=None,
        keep_history=True,
        model="gpt-4o" if model == AnalysisModel.CHATGPT else "mistral-nemo:latest"
    )

    logging.debug(response)
    return __parse_response(response)

async def process_images(workdir, images, on_slide_processed, custom_prompt, model):
    controller = AIController()

    interactions = [
        {
            "prompt": "Привет, твоя задача подробно законспектировать презентацию, написать рекомендации по ее улучшению. В следующих сообщениях я буду писать по 1й картинке с ее номером. После того как я отправлю слайд ты должен в ответном сообщении написать подробное описание слайда с учетом картинок их расположения, в том числе состояние графиков. Начнем",
            "image": None,
            "keep_history": False
        }
    ]

    for i, file in enumerate(images):
        interactions.append({
            "prompt": f"Слайд {i + 1}",
            "image": file,
            "keep_history": True
        })

    end_prompt = "Отлично! Теперь напиши 4 блока каждый из который начинается на AMNx и заканчивается на AMNENDx где x номер блока. Блоки: теги #, краткая анотация и описание, структура презентации и ключевые идеи, идеи по улучшению презентации (оформление текст картинки)."
    if custom_prompt is not None and custom_prompt != "":
        end_prompt += "\nУчти пожелания пользователя: " + custom_prompt

    interactions.append({
        "prompt": end_prompt,
        "image": None,
        "keep_history": True
    })

    response = ""
    for id, interaction in enumerate(interactions):
        logging.debug(f"\nОтправка запроса: {interaction['prompt']}")
        response = await controller.run_interaction(
            prompt=interaction["prompt"],
            image_path=interaction.get("image"),
            keep_history=interaction.get("keep_history", False),
            model="gpt-4o" if model == AnalysisModel.CHATGPT else "mistral-nemo:latest"
        )
        logging.debug(response)
        await on_slide_processed(response, id, len(interactions))

    return __parse_response(response)

def __parse_response(response: str):
    response = response.replace("#", "")
    response = response.replace("*", "")

    tags_response = response[response.find("AMN1") + 4:response.find("AMNEND1")]
    annotation_response = response[response.find("AMN2") + 4:response.find("AMNEND2")]
    structure_response = response[response.find("AMN3") + 4:response.find("AMNEND3")]
    recommendations_response = response[response.find("AMN4") + 4:response.find("AMNEND4")]
    return {"tags": tags_response, "summary": annotation_response, "structure": structure_response,
            "recommendations": recommendations_response}
