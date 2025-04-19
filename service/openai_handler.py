import aiohttp
import base64
from typing import List, Dict, Optional


class VisionAPIHandler:
    def __init__(self, api_token: str, api_base: str):
        self.api_token = api_token
        self.api_base = api_base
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
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}"
                }
            })

        return {"role": "user", "content": content}

    async def send_message(
            self,
            prompt: str,
            image_path: Optional[str] = None,
            model: str = "gpt-4o",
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


class OpenAIController:
    def __init__(self, config: Dict):
        self.config = config
        self.api_handler = VisionAPIHandler(
            api_token=config['API_TOKEN'],
            api_base=config['API_BASE']
        )

    async def run_interaction(
            self,
            prompt: str,
            image_path: Optional[str] = None,
            keep_history: bool = False
    ) -> str:
        return await self.api_handler.send_message(
            prompt=prompt,
            image_path=image_path,
            keep_history=keep_history
        )

async def process_text(slide_texts):
    CONFIG = {
        "API_BASE": "https://llm.rdfai.ru/api/providers/openai/v1/chat/completions",
        "API_TOKEN": "bd4183cb21ae36877c864a9412789e6fe6280c3b7e1a10f34f54975148a88bf6"
    }
    controller = OpenAIController(CONFIG)

    prompt = "Привет, твоя задача подробно законспектировать презентацию, написать рекомендации по ее улучшению. Далее я буду писать по 1му тексту каждого слайда с его номером."
    for i, text in enumerate(slide_texts):
        prompt += f"\nСлайд {i+1}:\nf{slide_texts}"

    prompt += "\nОтлично! Теперь напиши 4 блока каждый из который начинается на AMNx и заканчивается на AMNENDx где x номер блока. Блоки: теги #, краткая анотация и описание, структура презентации и ключевые идеи, идеи по улучшению презентации (оформление текст картинки)."

    response = await controller.run_interaction(
        prompt=prompt,
        image_path=None,
        keep_history=True
    )

    print(response)
    return __parse_response(response)

async def process_images(workdir, images, on_slide_processed):
    CONFIG = {
        "API_BASE": "https://llm.rdfai.ru/api/providers/openai/v1/chat/completions",
        "API_TOKEN": "bd4183cb21ae36877c864a9412789e6fe6280c3b7e1a10f34f54975148a88bf6"
    }

    controller = OpenAIController(CONFIG)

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

    interactions.append({
        "prompt": "Отлично! Теперь напиши 4 блока каждый из который начинается на AMNx и заканчивается на AMNENDx где x номер блока. Блоки: теги #, краткая анотация и описание, структура презентации и ключевые идеи, идеи по улучшению презентации (оформление текст картинки).",
        "image": None,
        "keep_history": True
    })

    response = ""
    for id, interaction in enumerate(interactions):
        print(f"\nОтправка запроса: {interaction['prompt']}")
        response = await controller.run_interaction(
            prompt=interaction["prompt"],
            image_path=interaction.get("image"),
            keep_history=interaction.get("keep_history", False)
        )
        print("Ответ от модели:")
        print(response)
        await on_slide_processed(response, id, len(interactions))

    return __parse_response(response)

def __parse_response(response):
    tags_response = response[response.find("AMN1") + 4:response.find("AMNEND1")]
    annotation_response = response[response.find("AMN2") + 4:response.find("AMNEND2")]
    structure_response = response[response.find("AMN3") + 4:response.find("AMNEND3")]
    recommendations_response = response[response.find("AMN4") + 4:response.find("AMNEND4")]
    return {"tags": tags_response, "annotation": annotation_response, "structure": structure_response,
            "recommendations": recommendations_response}
