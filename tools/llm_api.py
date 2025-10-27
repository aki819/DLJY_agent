import yaml
from openai import OpenAI
import httpx

with open('config/config.yaml', 'r', encoding='utf-8') as f:
    config = yaml.load(f, Loader=yaml.FullLoader)

model_config_big = config['model_big']
model_config_small = config['model_small']
headers_big = model_config_big.get('headers', None)
headers_small = model_config_small.get('headers', None)
if headers_big:
    CLIENT_BIG = OpenAI(
        api_key= model_config_big.get('key', '') if model_config_big.get('key', '') else "EMPTY",
        base_url=model_config_big['url'],
        timeout=model_config_big['timeout'],
        max_retries=model_config_big['max_retries'],
        http_client=httpx.Client(
            headers={
                "AI-BUSINESS-ID": headers_big['AI-BUSINESS-ID'],
                "AI-APP-KEY": headers_big['AI-APP-KEY'],
                "AI-SIGNATURE": headers_big['AI-SIGNATURE'],
            }
        ),
    )
else:
    CLIENT_BIG = OpenAI(
        api_key= model_config_big.get('key', '') if model_config_big.get('key', '') else "EMPTY",
        base_url=model_config_big['url'],
        timeout=model_config_big['timeout'],
        max_retries=model_config_big['max_retries'],
    )

if headers_small:
    CLIENT_SMALL = OpenAI(
        api_key= model_config_small.get('key', '') if model_config_small.get('key', '') else "EMPTY",
        base_url=model_config_small['url'],
        timeout=model_config_small['timeout'],
        max_retries=model_config_small['max_retries'],
        http_client=httpx.Client(
            headers={
                "AI-BUSINESS-ID": headers_small['AI-BUSINESS-ID'],
                "AI-APP-KEY": headers_small['AI-APP-KEY'],
                "AI-SIGNATURE": headers_small['AI-SIGNATURE'],
            }
        ),
    )
else:
    CLIENT_SMALL = OpenAI(
        api_key= model_config_small.get('key', '') if model_config_small.get('key', '') else "EMPTY",
        base_url=model_config_small['url'],
        timeout=model_config_small['timeout'],
        max_retries=model_config_small['max_retries'],
    )

def llm_api(messages, **kwargs):    
    model_scale = kwargs.get('model', 'big')
    enable_thinking = kwargs.get('enable_thinking', True)
    if model_scale == 'big':
        llm_model = CLIENT_BIG
        model_config = config['model_big']
    elif model_scale == 'small':
        llm_model = CLIENT_SMALL
        model_config = config['model_small']
    model = model_config['model_name']
    max_tokens = kwargs.get('max_tokens', 5000)
    temperature = kwargs.get('temperature', 0.0)
    top_p = kwargs.get('top_p', 0.6)
    try:
        if not enable_thinking:
            extra_body = {"chat_template_kwargs": {"enable_thinking": False}}
        else:
            extra_body = None

        chat_params = {
            "messages": messages,
            "model": model,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
        }
        if extra_body is not None:
            chat_params["extra_body"] = extra_body

        chat_completion = llm_model.chat.completions.create(**chat_params)
        response = chat_completion.choices[0].message.content

        rethink_time = 0
        while '</think>' not in response and enable_thinking and rethink_time < 5:
            print(f"query rewrite rethinking...{rethink_time}")
            chat_completion = llm_model.chat.completions.create(**chat_params)
            response = chat_completion.choices[0].message.content
            rethink_time+=1
        
        # 只返回</think>后面的部分
        if '</think>' in response:
            response = response.split('</think>')[-1].strip()

    except Exception as e:
        return repr(e), False
    return response, True