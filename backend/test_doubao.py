#!/usr/bin/env python
"""
测试豆包API连接

运行: python test_doubao.py
"""

from openai import OpenAI

# 豆包API配置
api_key = 'e2830736-b33d-41ec-8bb3-dd00fbfadf0e'
base_url = 'https://aihub.gz4399.com/v1'
model = 'Doubao-pro-32k'

print("=" * 50)
print("测试豆包API连接")
print("=" * 50)

try:
    # 初始化客户端
    print(f"\n1. 初始化客户端...")
    print(f"   Base URL: {base_url}")
    print(f"   Model: {model}")
    
    client = OpenAI(
        api_key=api_key,
        base_url=base_url
    )
    
    # 测试简单对话
    print(f"\n2. 发送测试请求...")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful assistant."
            },
            {
                "role": "user",
                "content": "请用中文说'你好'"
            }
        ],
        temperature=0.7,
        max_tokens=100
    )
    
    print(f"\n3. ✅ API调用成功！")
    print(f"   响应: {response.choices[0].message.content}")
    
    # 测试翻译功能
    print(f"\n4. 测试翻译功能...")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a professional translator. Translate the following English text to Chinese."
            },
            {
                "role": "user",
                "content": "Hello, this is a test. The stock market is performing well today."
            }
        ],
        temperature=0.3,
        max_tokens=500
    )
    
    print(f"\n5. ✅ 翻译测试成功！")
    print(f"   原文: Hello, this is a test. The stock market is performing well today.")
    print(f"   译文: {response.choices[0].message.content}")
    
    print(f"\n" + "=" * 50)
    print("✅ 所有测试通过！豆包API工作正常。")
    print("=" * 50)
    
except Exception as e:
    print(f"\n❌ 错误: {str(e)}")
    print(f"\n详细错误信息:")
    import traceback
    traceback.print_exc()
    
    print(f"\n" + "=" * 50)
    print("❌ 测试失败！请检查:")
    print("1. API Key是否正确")
    print("2. Base URL是否可访问")
    print("3. 模型名称是否正确")
    print("=" * 50)
