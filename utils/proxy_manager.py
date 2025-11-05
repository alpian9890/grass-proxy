import asyncio
import random
from typing import List, Set, Optional
from pathlib import Path
from loguru import logger

class ProxyManager:
    def __init__(self, proxy_file: str):
        self.proxy_file = proxy_file
        self.all_proxies: List[str] = []
        self.active_proxies: Set[str] = set()
        self.failed_proxies: Set[str] = set()
        self._lock = asyncio.Lock()
        self._load_proxies()
    
    def _load_proxies(self) -> None:
        try:
            with open(self.proxy_file, 'r') as f:
                self.all_proxies = [line.strip() for line in f if line.strip()]
            logger.info(f"Loaded {len(self.all_proxies)} proxies from {self.proxy_file}")
        except FileNotFoundError:
            logger.error(f"Proxy file '{self.proxy_file}' not found")
            raise
    
    async def get_proxy(self, count: int = 1) -> List[str]:
        async with self._lock:
            available_proxies = [p for p in self.all_proxies if p not in self.failed_proxies]
            
            if not available_proxies:
                logger.warning("No available proxies. Resetting failed proxies list...")
                self.failed_proxies.clear()
                available_proxies = self.all_proxies.copy()
            
            if len(available_proxies) < count:
                logger.warning(f"Requested {count} proxies but only {len(available_proxies)} available")
                count = len(available_proxies)
            
            selected = random.sample(available_proxies, count)
            self.active_proxies.update(selected)
            return selected
    
    async def mark_proxy_failed(self, proxy: str) -> None:
        async with self._lock:
            self.failed_proxies.add(proxy)
            self.active_proxies.discard(proxy)
            await self._remove_from_file(proxy)
            logger.warning(f"Marked proxy as failed: {proxy}")
    
    async def release_proxy(self, proxy: str) -> None:
        async with self._lock:
            self.active_proxies.discard(proxy)
    
    async def get_replacement_proxy(self, failed_proxy: str) -> Optional[str]:
        await self.mark_proxy_failed(failed_proxy)
        
        async with self._lock:
            available_proxies = [
                p for p in self.all_proxies 
                if p not in self.failed_proxies and p not in self.active_proxies
            ]
            
            if not available_proxies:
                logger.warning("No replacement proxy available")
                return None
            
            new_proxy = random.choice(available_proxies)
            self.active_proxies.add(new_proxy)
            return new_proxy
    
    async def _remove_from_file(self, proxy: str) -> None:
        try:
            with open(self.proxy_file, 'r') as f:
                lines = f.readlines()
            
            with open(self.proxy_file, 'w') as f:
                for line in lines:
                    if line.strip() != proxy:
                        f.write(line)
            
            self.all_proxies = [p for p in self.all_proxies if p != proxy]
        except Exception as e:
            logger.error(f"Failed to remove proxy from file: {e}")
    
    def get_stats(self) -> dict:
        return {
            "total": len(self.all_proxies),
            "active": len(self.active_proxies),
            "failed": len(self.failed_proxies),
            "available": len([p for p in self.all_proxies if p not in self.failed_proxies])
        }
