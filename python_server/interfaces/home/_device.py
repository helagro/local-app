from dataclasses import dataclass
import interfaces.home._api as api
import time


@dataclass
class Group:
    device_names: list[str]

    def __post_init__(self):
        from config import get_cached

        config = get_cached()
        if not config:
            raise Exception("Config not loaded")

        self.device_ids: list[str] = [config.home.devices[name] for name in self.device_names]

    # getters -------------------------------------------------------------------- #

    def is_some_on(self) -> bool:
        for id in self.device_ids:
            if api.is_on(id):
                return True

        return False

    # switch actions -------------------------------------------------------------------- #

    def turn_on(self):
        for id in self.device_ids:
            api.switch(id, 'on')
            time.sleep(0.1)  

    def turn_off(self):
        for id in self.device_ids:
            api.switch(id, 'off')
            time.sleep(0.1)  

    def toggle(self):
        is_on = self.is_some_on()

        if is_on:
            self.turn_off()
        else:
            self.turn_on()

    def toggle_individually(self):
        for id in self.device_ids:
            api.switch(id, 'toggle')
            time.sleep(0.1)  

    # complex actions ------------------------------------------------------------ #

    def level(self, level: int):
        for id in self.device_ids:
            api.brightness(id, level)

    def color(self, color: str | int):
        from config import get_cached
        config = get_cached()

        color_code = config.home.colors.get(color, color) if (config and color in config.home.colors) else color

        for id in self.device_ids:
            api.color(id, color_code)

    def switch_custom(self, state: api.DeviceState, payload: api.Payload):
        for id in self.device_ids:
            api.switch_custom(id, state, payload)
