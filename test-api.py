from openai import OpenAI

# 官方标准写法
client = OpenAI(
    base_url="https://api-inference.modelscope.cn/v1",
    api_key="ms-f63813cc-c3e8-452e-a643-6a23da6a08e3"
)

res = client.chat.completions.create(
    model="Qwen/Qwen3.5-35B-A3B",
    messages=[{"role":"user","content":"你好"}]
)
print(res.choices[0].message.content)