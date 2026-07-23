"""
角色注册表 - 工厂模式管理所有可用角色
"""

import os


class CharacterRegistry:
    """角色注册表，单例模式"""

    _instance = None
    _characters = {}  # character_id -> character_class
    _characters_dir = ''

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def set_characters_dir(cls, path):
        """设置角色目录"""
        cls._characters_dir = path

    @classmethod
    def register(cls, character_id, character_class):
        """注册角色类"""
        cls._characters[character_id] = character_class

    @classmethod
    def get(cls, character_id):
        """获取角色实例"""
        if character_id not in cls._characters:
            raise ValueError(f"Unknown character: {character_id}")
        return cls._characters[character_id](cls._characters_dir)

    @classmethod
    def list_available(cls):
        """列出所有可用角色，返回 [(id, display_name), ...]"""
        result = []
        for cid, ccls in cls._characters.items():
            # 实例化一次获取 display_name
            try:
                inst = ccls(cls._characters_dir)
                result.append((cid, inst.display_name))
            except Exception:
                result.append((cid, cid))
        return result

    @classmethod
    def first(cls):
        """获取第一个可用角色的 id"""
        if cls._characters:
            return list(cls._characters.keys())[0]
        return None
