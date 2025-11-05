import json
import os
from typing import Dict, Any, List
from pathlib import Path

class Settings:
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file '{self.config_path}' not found")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in configuration file: {e}")
    
    @property
    def default_user_id(self) -> str:
        return self.config.get("default_user_id", "")
    
    @property
    def websocket_server(self) -> str:
        return self.config.get("websocket", {}).get("server_hostname", "proxy2.wynd.network")
    
    @property
    def websocket_ports(self) -> List[int]:
        return self.config.get("websocket", {}).get("ports", [4444, 4650])
    
    @property
    def ping_interval(self) -> int:
        return self.config.get("websocket", {}).get("ping_interval", 10)
    
    @property
    def reconnect_delay_min(self) -> float:
        return self.config.get("websocket", {}).get("reconnect_delay_min", 0.1)
    
    @property
    def reconnect_delay_max(self) -> float:
        return self.config.get("websocket", {}).get("reconnect_delay_max", 1.0)
    
    @property
    def extension_version(self) -> str:
        return self.config.get("websocket", {}).get("version", "4.26.2")
    
    @property
    def extension_id(self) -> str:
        return self.config.get("websocket", {}).get("extension_id", "lkbnfiajjmbhnfledhphioinpickokdi")
    
    @property
    def proxy_file(self) -> str:
        return self.config.get("proxy", {}).get("file", "proxy.txt")
    
    @property
    def default_proxy_count(self) -> int:
        return self.config.get("proxy", {}).get("default_count", 10)
    
    @property
    def max_concurrent_connections(self) -> int:
        return self.config.get("proxy", {}).get("max_concurrent", 100)
    
    @property
    def log_level(self) -> str:
        return self.config.get("logging", {}).get("level", "INFO")
    
    @property
    def log_format(self) -> str:
        return self.config.get("logging", {}).get("format", "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>")
    
    @property
    def log_rotation(self) -> str:
        return self.config.get("logging", {}).get("rotation", "10 MB")
    
    @property
    def log_retention(self) -> str:
        return self.config.get("logging", {}).get("retention", "7 days")
