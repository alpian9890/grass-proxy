import asyncio
import signal
import sys
from typing import Dict, Set
from loguru import logger

from config import Settings
from utils import setup_logger, ProxyManager
from core import WebSocketClient

class GrassBot:
    def __init__(self):
        self.settings = Settings()
        setup_logger(self.settings)
        self.proxy_manager = ProxyManager(self.settings.proxy_file)
        self.user_id = self._get_user_id()
        self.tasks: Dict[asyncio.Task, str] = {}
        self.shutdown_event = asyncio.Event()
    
    def _get_user_id(self) -> str:
        default_id = self.settings.default_user_id
        
        if default_id:
            logger.info(f"Default User ID from config: {default_id}")
            user_input = input(f'Enter User ID (press Enter to use default: {default_id}): ').strip()
            return user_input if user_input else default_id
        else:
            while True:
                user_input = input('Enter User ID (required): ').strip()
                if user_input:
                    return user_input
                logger.error("User ID cannot be empty!")
    
    def _get_proxy_count(self) -> int:
        default_count = self.settings.default_proxy_count
        max_count = self.settings.max_concurrent_connections
        
        logger.info(f"Default proxy count: {default_count}, Max allowed: {max_count}")
        
        while True:
            user_input = input(f'Enter number of proxies to use (press Enter for default {default_count}): ').strip()
            
            if not user_input:
                return default_count
            
            try:
                count = int(user_input)
                if count <= 0:
                    logger.error("Number must be positive!")
                    continue
                if count > max_count:
                    logger.warning(f"Exceeded max limit ({max_count}). Using {max_count}")
                    return max_count
                return count
            except ValueError:
                logger.error("Please enter a valid number!")
    
    async def _run_connection(self, proxy: str) -> None:
        client = WebSocketClient(self.settings, self.user_id)
        result = await client.connect(proxy)
        
        if result is False:
            logger.info(f"Connection failed for {proxy}, getting replacement...")
            replacement = await self.proxy_manager.get_replacement_proxy(proxy)
            if replacement:
                return replacement
        return None
    
    async def run(self) -> None:
        proxy_count = self._get_proxy_count()
        
        stats = self.proxy_manager.get_stats()
        logger.info(f"Proxy stats: {stats}")
        
        if stats['available'] < proxy_count:
            logger.warning(f"Only {stats['available']} proxies available, adjusting count")
            proxy_count = stats['available']
        
        if proxy_count == 0:
            logger.error("No proxies available! Exiting.")
            return
        
        proxies = await self.proxy_manager.get_proxy(proxy_count)
        logger.info(f"Starting {len(proxies)} concurrent connections...")
        
        for proxy in proxies:
            task = asyncio.create_task(self._run_connection(proxy))
            self.tasks[task] = proxy
        
        try:
            while self.tasks and not self.shutdown_event.is_set():
                done, pending = await asyncio.wait(
                    self.tasks.keys(),
                    return_when=asyncio.FIRST_COMPLETED,
                    timeout=1.0
                )
                
                for task in done:
                    old_proxy = self.tasks.pop(task)
                    
                    try:
                        replacement_proxy = task.result()
                        if replacement_proxy:
                            logger.info(f"Starting new connection with replacement proxy: {replacement_proxy}")
                            new_task = asyncio.create_task(self._run_connection(replacement_proxy))
                            self.tasks[new_task] = replacement_proxy
                    except Exception as e:
                        logger.error(f"Task error for {old_proxy}: {e}")
                
                if not self.tasks:
                    logger.warning("No active tasks remaining")
                    break
        
        except asyncio.CancelledError:
            logger.info("Main loop cancelled")
        finally:
            await self._cleanup()
    
    async def _cleanup(self) -> None:
        logger.info("Cleaning up...")
        
        for task in self.tasks.keys():
            if not task.done():
                task.cancel()
        
        if self.tasks:
            await asyncio.gather(*self.tasks.keys(), return_exceptions=True)
        
        logger.info("Cleanup completed")
    
    def _signal_handler(self) -> None:
        logger.info("Shutdown signal received")
        self.shutdown_event.set()

async def main():
    bot = GrassBot()
    
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, bot._signal_handler)
    
    try:
        await bot.run()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        logger.info("Bot stopped")

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Exiting...")
