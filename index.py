
import argparse
import select
from selenium.webdriver.common.by import By

from browser_automation import BrowserManager, Node
from utils import Utility
from w_bitget import Setup as BitgetSetup, Auto as BitgetAuto

PROJECT_URL = "https://hub.morphl2.io/loyalty?referral_code=EXALJAYT"

class Setup:
    def __init__(self, node: Node, profile) -> None:
        self.node = node
        self.profile = profile
        self.bitget_setup = BitgetSetup(node, profile)
        
    def _run(self):
        self.bitget_setup._run()
        self.node.new_tab(f'{PROJECT_URL}', method="get")
        Utility.wait_time(10)

class Auto:
    def __init__(self, node: Node, profile: dict) -> None:
        self.driver = node._driver
        self.node = node
        self.profile_name = profile.get('profile_name')
        self.bitget_auto = BitgetAuto(node, profile)

    def loaded(self):
        try_times = 2
        while try_times > 0:
            if self.node.find(By.XPATH, '//span[contains(text(),"Welcome to Morph HUB")]'):
                self.node.scroll_to_bottom()
                self.node.log('Tab đã loaded')
                return True
            try_times -=1
            if try_times > 0:
                self.node.reload_tab()
        self.node.snapshot(f'Không thể load trang thành công')
        
    def login(self):
        btn_connect = None
        btn_connected = None
        btns = self.node.find_all(By.TAG_NAME, 'button')
        for btn in btns:
            if "Connect Wallet".lower() in btn.text.lower():
                self.node.log("Tìm thấy nút Connect Wallet")
                btn_connect = btn
                break
            if btn.get_attribute("aria-haspopup") == "menu":
                self.node.log("Có nút menu → có thể đã ký ví, kiểm tra thêm")
                btn_connected = btn
                break
        
        check = False
        if btn_connect:
            self.node.click(btn_connect)
            selectors = [
                (By.CSS_SELECTOR, '[data-testid="dynamic-modal-shadow"]'),
                (By.CSS_SELECTOR, '[class="list-tile__children"]')
            ]
            button = self.node.find_in_shadow(selectors=selectors)
            if button and "Bitget".lower() in button.text.lower():
                self.node.click(button)
                self.bitget_auto.confirm('connect')
                self.bitget_auto.confirm('agree')
                check = True

        is_signed = None
        if btn_connected or check:
            for _ in range(2):
                span_els = self.node.find_all(By.TAG_NAME,'span')
                for span in span_els:
                    if "Balance".lower() in span.text.lower():
                        self.node.log("Login thành công")
                        is_signed = True
                        return True
                if is_signed:
                    break

                p_els = self.node.find_all(By.TAG_NAME, 'p')
                for p in p_els:
                    if "your balance" in p.text.lower():
                        is_signed = False
                        break

                if is_signed == False:
                    if not self.bitget_auto.confirm('Agree'):
                        is_signed = None
                        break

                if is_signed is None:
                    self.node.log(f'Không thể xác định lỗi ký ví')
            self.node.snapshot(f'login thất bại')
            return False

    def task_check_in(self):
        self.node.reload_tab()
        self.loaded()
        btns = self.node.find_all(By.TAG_NAME, 'button')
        for btn in btns:
            btn_text = btn.text.lower()
            if "check in" in btn_text:
                self.node.scroll_to(btn)
                self.node.click(btn)
                return True

    def swap_eth_to_usdc(self):
        input_token = self.node.get_text(By.XPATH, '//div[@id="swap-currency-input"]//button')
        output_token = self.node.get_text(By.XPATH, '//div[@id="swap-currency-output"]//button')
        if input_token == 'ETH' and output_token == 'USDC':
            self.node.find_and_input(By.XPATH, '//div[@id="swap-currency-input"]//input', '0.000001')
            if not self.node.find_and_click(By.XPATH, '//*[@id="swap-button" and not(@disabled)]'):
                self.node.log(f'Không thể click swap')
                return
            self.node.find_and_click(By.CSS_SELECTOR, '[data-testid="confirm-swap-button"]')
            if self.bitget_auto.confirm('confirm'):
                return True

    def swap_connect(self):
        if not self.node.find(By.CSS_SELECTOR, '[id="AppHeader"]'):
            self.node.log(f'Chưa load xong trang')
            return

        btns = self.node.find_all(By.TAG_NAME, 'button')
        btn_connect = None
        for btn in btns:
            btn_text = btn.text.lower()
            if '0x' in btn_text:
                if self.node.find_and_click(By.XPATH, '//button[contains(text(),"to Morph")]'):
                    self.bitget_auto.confirm('approve')
                self.bitget_auto.confirm('agree')
                if self.node.find(By.CSS_SELECTOR, '[id="swap-button"]'):
                    self.node.log(f'Đã connect')
                    return True
                break
                
            if 'connect wallet' in btn_text:
                self.node.log(f'Cần connect ví')
                btn_connect = btn
                break
        
        if btn_connect:
            self.node.click(btn_connect)
            selectors = [
                (By.CSS_SELECTOR, 'w3m-modal'),
                (By.CSS_SELECTOR, 'w3m-router'),
                (By.CSS_SELECTOR, 'w3m-connect-view'),
                (By.CSS_SELECTOR, 'w3m-wallet-login-list'),
                (By.CSS_SELECTOR, 'w3m-connector-list'),
                (By.CSS_SELECTOR, 'w3m-connect-injected-widget'),
                (By.CSS_SELECTOR, '[name="Bitget Wallet"]')
            ]
            btn_bitget = self.node.find_in_shadow(selectors=selectors)
            if btn_bitget:
                self.node.click(btn_bitget)
                self.bitget_auto.confirm('connect')
                self.bitget_auto.confirm('approve')
                if self.bitget_auto.confirm('agree'):
                    return True
        
    def task_to_usdc(self):
        self.node.switch_tab(f'{PROJECT_URL}')
        self.node.reload_tab()
        self.loaded()

        a_els = self.node.find_all(By.TAG_NAME, 'a')
        a_swap = None

        for a in a_els:
            if a.get_attribute('label') == 'Swap Now':
                a_swap = a
                break
        if a_swap is None:
            return

        self.node.scroll_to(a_swap)
        self.node.click(a_swap)
        self.node.switch_tab('BulbaSwap', 'title')
        if not self.swap_connect():
            return
        if self.swap_eth_to_usdc():
            return True

    def mint_img(self):
        for _ in range(3):
            img_input = self.node.find(By.XPATH, '//div/img')
            if img_input:
                self.node.click(img_input)
                self.node.find_and_click(By.XPATH, "//button[contains(text(), 'MORPH')]")
                status = self.node.get_text(By.CSS_SELECTOR, '[role="status"]')

                if status:
                    if "sending" in status.lower():
                        if not self.bitget_auto.confirm('confirm'):
                            self.node.reload_tab()
                            continue
                        return True

                    elif "connect your wallet" in status.lower():
                        btn_connect = None
                        btns = self.node.find_all(By.TAG_NAME, 'button')
                        for btn in btns:
                            btn_text = btn.text.lower()
                            if '0x' in btn_text:
                                btn_connect = btn
                                break
                        if btn_connect:
                            self.node.click(btn_connect)
                            self.node.find_and_click(By.XPATH, '//div[contains(text(), "Disconnect")]')
                        if not self.mint_connect():
                            return
                        self.node.reload_tab()
                        

    def mint_connect(self):
        for _ in range(2):
            img_input = self.node.find(By.XPATH, '//div/img')
            if not img_input:
                self.node.log(f'Load chưa thành công')
                return
            btns = self.node.find_all(By.TAG_NAME, 'button')
            btn_connect = None
            for btn  in btns:
                btn_text = btn.text.lower()
                if 'Connect Wallet'.lower() in btn_text:
                    btn_connect = btn
                    break
                elif '0x' in btn_text:
                    self.node.log(f'Đã connect')
                    return True
            
            if btn_connect:
                self.node.click(btn_connect)
                if self.node.find(By.CSS_SELECTOR, '[role="document"]', timeout=5):
                    self.node.find_and_click(By.XPATH, '//div[contains(text(),"Bitget Wallet")]')
                    self.bitget_auto.confirm('connect')
                    self.bitget_auto.confirm('approve')
                    self.bitget_auto.confirm('agree')
                    return True

    def task_mint(self):
        self.node.switch_tab(f'{PROJECT_URL}')
        self.node.reload_tab()
        self.loaded()

        a_els = self.node.find_all(By.TAG_NAME, 'a')
        a_swap = None

        for a in a_els:
            if a.get_attribute('label') == "Mint Meme On Morph'd":
                a_swap = a
                break
        if a_swap is None:
            return
        
        self.node.scroll_to(a_swap)
        self.node.click(a_swap)
        self.node.switch_tab("MORPH’D", 'title')
        if not self.mint_connect():
            return
        if self.mint_img():
            return True

    def _run(self):
        completed = []
        self.bitget_auto._run()
        self.bitget_auto.change_network_other('Morph')
        # loaded
        self.node.new_tab(f'{PROJECT_URL}', method='get')
        self.loaded()
        if not self.login():
            return

        if self.task_check_in():
            completed.append('check-in')
        
        if self.task_to_usdc():
            completed.append('swap')
        
        if self.task_mint():
            completed.append('mint')
        self.node.snapshot(f'Hoàn thành: {completed}')
        # input('Enter')
        

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--auto', action='store_true', help="Chạy ở chế độ tự động")
    parser.add_argument('--headless', action='store_true', help="Chạy trình duyệt ẩn")
    parser.add_argument('--disable-gpu', action='store_true', help="Tắt GPU")
    args = parser.parse_args()

    profiles = Utility.read_data('profile_name', 'pwd_wallet', 'pwd_email')
    max_profiles = Utility.read_config('MAX_PROFLIES')
    max_profiles = max_profiles[0] if max_profiles else 4
    
    if not profiles:
        print("Không có dữ liệu để chạy")
        exit()

    browser_manager = BrowserManager(AutoHandlerClass=Auto, SetupHandlerClass=Setup)
    browser_manager.config_extension('Bitget-Wallet-*.crx')
    browser_manager.run_terminal(
        profiles=profiles,
        max_concurrent_profiles=max_profiles,
        auto=args.auto,
        headless=args.headless,
        disable_gpu=args.disable_gpu,
    )