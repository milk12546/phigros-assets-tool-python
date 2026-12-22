import logging
import json
import subprocess

from src.config import TYPETREE_GENERATOR_DIR, _OUTPUT_DIR, Dirs


log = logging.getLogger(__name__)

MONO_HEADER = [
    {"m_Type": "PPtr<GameObject>", "m_Name": "m_GameObject", "m_Level": 1, "m_MetaFlag": 0},
    {"m_Type": "int", "m_Name": "m_FileID", "m_Level": 2, "m_MetaFlag": 0},
    {"m_Type": "SInt64", "m_Name": "m_PathID", "m_Level": 2, "m_MetaFlag": 0},
    {"m_Type": "UInt8", "m_Name": "m_Enabled", "m_Level": 1, "m_MetaFlag": 16384},
    {"m_Type": "PPtr<MonoScript>", "m_Name": "m_Script", "m_Level": 1, "m_MetaFlag": 0},
    {"m_Type": "int", "m_Name": "m_FileID", "m_Level": 2, "m_MetaFlag": 0},
    {"m_Type": "SInt64", "m_Name": "m_PathID", "m_Level": 2, "m_MetaFlag": 0},
    {"m_Type": "string", "m_Name": "m_Name", "m_Level": 1, "m_MetaFlag": 0},
    {"m_Type": "Array", "m_Name": "Array", "m_Level": 2, "m_MetaFlag": 16384},
    {"m_Type": "int", "m_Name": "size", "m_Level": 3, "m_MetaFlag": 0},
    {"m_Type": "char", "m_Name": "data", "m_Level": 3, "m_MetaFlag": 0},
]

class Dump:
    def __init__(self,unity_version: str,  so_path: str, dat_path: str):
        if not Dirs.Exists.typetree_generator_dir():
            raise FileNotFoundError(TYPETREE_GENERATOR_DIR)
        self.unity_version: str = unity_version
        self.so_path: str = so_path
        self.dat_path: str = dat_path

    def typetree_json(self) -> dict:
        cmd = [
            "dotnet",
            str(TYPETREE_GENERATOR_DIR / "TypeTreeGeneratorCLI.dll"),
            "-uv", self.unity_version,
            "-b", "AssetStudio",
            "-ia", self.so_path,
            "-im", self.dat_path,
        ]

        result = subprocess.run(cmd, capture_output=True, encoding="utf-8", check=True)
        lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]

        target_classes = {
            "GameInformation",
            "GetCollectionControl",
            "TipsProvider",
            # "SEPlayer",
        }

        typetree_dict = {}
        for i in range(0, len(lines), 3):
            headers = lines[i]
            nodes_json = lines[i + 2]
            assembly, full_name = headers.split(" -  ", 1)
            if not target_classes or full_name in target_classes:
                typetree_dict[full_name] = json.loads(nodes_json)

        for class_name, nodes in typetree_dict.items():
            clean_nodes = []
            i = 0
            while i < len(nodes):
                node = nodes[i]
                if (
                    node.get("m_Type") == "List`1"
                    and i + 3 < len(nodes)
                    and nodes[i + 3].get("m_Type") == "List`1"
                ):
                    base_level = node["m_Level"]
                    i += 1
                    while i < len(nodes) and nodes[i]["m_Level"] > base_level:
                        i += 1
                    continue
                clean_nodes.append(node)
                i += 1

            if clean_nodes[0].get("m_Type") != "MonoBehaviour":
                base = {"m_Type": "MonoBehaviour", "m_Name": "Base", "m_Level": 0, "m_MetaFlag": 0}
                typetree_dict[class_name] = [base] + MONO_HEADER + clean_nodes[1:]

        return typetree_dict
