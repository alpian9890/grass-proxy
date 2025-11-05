import asyncio
import json
import ssl
import time
import uuid
from typing import Optional
from loguru import logger
from websockets_proxy import Proxy, proxy_connect

from config.settings import Settings

class WebSocketClient:
    FATAL_ERRORS = [
        "[SSL: WRONG_VERSION_NUMBER]",
        "invalid length of packed IP address string",
        "Empty connect reply",
        "Device creation limit exceeded",
        "sent 1011 (internal error) keepalive ping timeout; no close frame received"
    ]
    
    def __init__(self, settings: Settings, user_id: str):
        self.settings = settings
        self.user_id = user_id
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    
    def _create_ssl_context(self) -> ssl.SSLContext:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        return ssl_context
    
    def _generate_device_id(self, proxy: str) -> str:
        return str(uuid.uuid3(uuid.NAMESPACE_DNS, proxy))
    
    async def connect(self, proxy: str) -> Optional[bool]:
        device_id = self._generate_device_id(proxy)
        logger.info(f"[{proxy}] Device ID: {device_id}")
        
        while True:
            try:
                await asyncio.sleep(self.settings.reconnect_delay_min)
                
                ssl_context = self._create_ssl_context()
                proxy_obj = Proxy.from_url(proxy)
                
                connected = False
                for port in self.settings.websocket_ports:
                    if connected:
                        break
                    
                    uri = f"wss://{self.settings.websocket_server}:{port}/"
                    
                    try:
                        async with proxy_connect(
                            uri,
                            proxy=proxy_obj,
                            ssl=ssl_context,
                            extra_headers={
                                "Origin": f"chrome-extension://{self.settings.extension_id}",
                                "User-Agent": self.user_agent
                            }
                        ) as websocket:
                            logger.success(f"[{proxy}] Connected to {uri}")
                            connected = True
                            
                            ping_task = asyncio.create_task(self._send_ping(websocket, proxy))
                            
                            try:
                                await self._handle_messages(websocket, device_id, proxy)
                            finally:
                                ping_task.cancel()
                                try:
                                    await ping_task
                                except asyncio.CancelledError:
                                    pass
                    
                    except Exception as e:
                        logger.debug(f"[{proxy}] Failed to connect to port {port}: {str(e)}")
                        continue
                
                if not connected:
                    raise Exception("Failed to connect to any port")
            
            except Exception as e:
                error_msg = str(e)
                logger.error(f"[{proxy}] Connection error: {error_msg}")
                
                if any(fatal_error in error_msg for fatal_error in self.FATAL_ERRORS):
                    logger.warning(f"[{proxy}] Fatal error detected, marking proxy as failed")
                    return False
                
                await asyncio.sleep(self.settings.reconnect_delay_max)
    
    async def _send_ping(self, websocket, proxy: str) -> None:
        try:
            while True:
                ping_message = {
                    "id": str(uuid.uuid4()),
                    "version": "1.0.0",
                    "action": "PING",
                    "data": {}
                }
                logger.debug(f"[{proxy}] Sending PING: {ping_message}")
                await websocket.send(json.dumps(ping_message))
                await asyncio.sleep(self.settings.ping_interval)
        except asyncio.CancelledError:
            logger.debug(f"[{proxy}] Ping task cancelled")
            raise
        except Exception as e:
            logger.error(f"[{proxy}] Error in ping task: {e}")
            raise
    
    async def _handle_messages(self, websocket, device_id: str, proxy: str) -> None:
        async for message in websocket:
            try:
                data = json.loads(message)
                logger.info(f"[{proxy}] Received: {data}")
                
                if data.get("action") == "AUTH":
                    await self._handle_auth(websocket, data, device_id, proxy)
                elif data.get("action") == "PONG":
                    await self._handle_pong(websocket, data, proxy)
            
            except json.JSONDecodeError as e:
                logger.error(f"[{proxy}] Failed to parse message: {e}")
            except Exception as e:
                logger.error(f"[{proxy}] Error handling message: {e}")
    
    async def _handle_auth(self, websocket, message: dict, device_id: str, proxy: str) -> None:
        auth_response = {
            "id": message["id"],
            "origin_action": "AUTH",
            "result": {
                "browser_id": device_id,
                "user_id": self.user_id,
                "user_agent": self.user_agent,
                "timestamp": int(time.time()),
                "device_type": "extension",
                "version": self.settings.extension_version,
                "extension_id": self.settings.extension_id
            }
        }
        logger.debug(f"[{proxy}] Sending AUTH response: {auth_response}")
        await websocket.send(json.dumps(auth_response))
    
    async def _handle_pong(self, websocket, message: dict, proxy: str) -> None:
        pong_response = {
            "id": message["id"],
            "origin_action": "PONG"
        }
        logger.debug(f"[{proxy}] Sending PONG response: {pong_response}")
        await websocket.send(json.dumps(pong_response))
