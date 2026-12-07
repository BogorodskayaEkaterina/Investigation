import openai
import base64
import httpx
import os


class AIAssistant:
    def __init__(self, api_key: str, http_client: httpx.Client = None, base_url: str = None):
        self.api_key = api_key
        self.base_url = base_url or 'https://openrouter.ai/api/v1'
        
        if http_client:
            self.client = openai.OpenAI(
                api_key=api_key,
                http_client=http_client,
                base_url=self.base_url
            )
        else:
            self.client = openai.OpenAI(
                api_key=api_key,
                timeout=100.0,
                base_url=self.base_url
            )

        self.model = 'meta-llama/llama-3-8b-instruct'
        self.img_model = 'openai/gpt-4o'

    def ask_question(self, question: str, context: dict) -> str:
        context_text = self._format_context(context)
        system_prompt = 'Ты - супер-AI-помощник детектива. Отвечай конкретно на основе данных. Пиши ответы на русском языке четко и понятно. Не используй markdown-форматирование.'
        user_prompt = f'Контекст:\n{context_text}\n\nВопрос: {question}\n\nДай ответ на русском языке'
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_prompt}],
                temperature=0.7, max_tokens=1500
            )

            answer = response.choices[0].message.content
            return answer.replace('**', '').replace('###', '').strip()
        
        except Exception as e:
            return f'Ошибка AI: {str(e)}'
        
    def get_hints(self, context: dict) -> list:
        context_text = self._format_context(context)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': 'Ты - опытный детектив. Давай конкретные подсказки на русском языке, которые обязательно помогут расследованию. Форматируй ответ четко и понятно. Не используй markdown-форматирование.'},
                    {'role': 'user', 'content': f'Данные:\n{context_text}\n\nДай несколько подсказок на русском языке, помоги в расследовании. Нумеруй их.'}
                ],
                temperature=0.7
            )
            hints_text = response.choices[0].message.content
            hints_text = hints_text.replace('**', '').replace('###', '')
            hints = [h.strip() for h in hints_text.split('\n') if h.strip() and not h.strip().startswith('#')]
            return hints
        
        except Exception as e:
            return [f'Ошибка: {str(e)}']
        
    def analyze_image(self, image_path: str, question: str = 'Проанализируй схему') -> str:
        try:
            if not os.path.exists(image_path):
                return f'Ошибка: файл не найден {image_path}'
            
            with open(image_path, 'rb') as img:
                image_data = img.read()
                base64_image = base64.b64encode(image_data).decode('utf-8')

            base64_image = base64_image.replace('\n', '').strip()

            if len(base64_image) > 4000000:
                return 'Ошибка: Изображение слишком большое. Максимум можно 4MB'
            
            response = self.client.chat.completions.create(
                model=self.img_model,
                messages=[{
                    'role': 'user',
                    'content': [
                        {'type': 'text', 'text': question},
                        {'type': 'image_url', 'image_url': {'url': f'data:image/png;base64,{base64_image}'}}
                    ]
                }],
                max_tokens=1500
            )
            answer = response.choices[0].message.content
            return answer.replace('**', '').replace('###', '').strip()
        
        except FileNotFoundError:
            return f'Файл не найден: {image_path}'
        
        except Exception as e:
            return f'Ошибка анализа: {str(e)}'

    def _format_context(self, context: dict) -> str:
        text = ''
        if context.get('case'):
            c = context['case']
            title = c.get('title', '')
            status = c.get('status', '')
            description = c.get('description', '')
            text += f'ДЕЛО: {title} ({status})\n{description}\n\n'

        if context.get('objects'):
            text += 'ОБЪЕКТЫ: \n'
            for obj in context['objects']:
                name = obj.get('name', '')
                description = obj.get('description', '')
                text += f'- {name}: {description}\n'
            text += '\n'

        if context.get('connections'):
            text += 'СВЯЗИ: \n'
            for conn in context['connections']:
                obj1 = conn.get('obj1', '')
                obj2 = conn.get('obj2', '')
                conn_type = conn.get('type', '')
                text += f'- {obj1} --[{conn_type}]--> {obj2}\n'
            text += '\n'
        
        if context.get('events'):
            text += 'ХРОНОЛОГИЯ: \n'
            for event in context['events']:
                date = event.get('date', '')
                description = event.get('description', '')
                text += f'- {date}: {description}\n'
        
        return text