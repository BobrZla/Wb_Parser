from seleniumbase import Driver
import time
from loguru import logger


USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
URL = 'https://www.wildberries.ru/'
COOKIE_NAME = 'x_wbaas_token'


class WbCookies:
    def __init__(
        self,
        user_agent: str = None,
        url: str = None,
        cookie_name: str = None
    ):
        self.user_agent = user_agent or USER_AGENT
        self.url = url or URL
        self.cookie_name = cookie_name or COOKIE_NAME
        
    def get_token(self) -> str:
        driver = Driver(
            uc=True,
            headed=False,
            headless=True,
            agent=self.user_agent
        )
        logger.info('Начинаем доставать токен.')
        try:
            driver.open(self.url)
            for attempt in range(5):
                cookies = driver.execute_cdp_cmd('Network.getAllCookies', {})
                for cookie in cookies.get('cookies'):
                    if cookie.get('name') == self.cookie_name:
                        logger.success('Достали токен.')
                        return cookie.get('value')
                    time.sleep(3)
                return

        finally:
            driver.quit()

def get_token():
    return WbCookies().get_token()


if __name__ == '__main__':
    token = WbCookies().get_token()
    logger.info(f'Токен: {token}')