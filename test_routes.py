import api.main

print('模块导入成功')
app = api.main.app
print('路由列表:')
for route in app.routes:
    if hasattr(route, 'path'):
        methods = getattr(route, 'methods', ['GET'])
        print(f'{route.path} - {methods}')
