import google.generativeai as genai

genai.configure(api_key="AIzaSyDmxqK6_fCNSw-DAqQM7p7j9gGHFcpRkJo")

for m in genai.list_models():
    print(m.name)