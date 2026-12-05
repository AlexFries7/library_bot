from environs import Env

env = Env()
env.read_env()

BOT_TOKEN = env.str('BOT_TOKEN')
ADMIN_ADS = env.list('ADMIN_IDS', subcast=int)
