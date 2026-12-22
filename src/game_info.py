import logging

import UnityPy

from src.config import TEMP_DIR, Dirs
from src.zipfile import ApkReader
from src.typrtree_generator import Dump


log = logging.getLogger(__name__)

def parser(apk: ApkReader) -> None:
    env = UnityPy.Environment()

    env.load_file(
        apk.read_bytes("assets/bin/Data/globalgamemanagers.assets"),
        name="assets/bin/Data/globalgamemanagers.assets",
    )
    env.load_file(
        apk.read_bytes("assets/bin/Data/level0"),
        name="assets/bin/Data/level0",
    )

    unity_version: str = env.objects[0].assets_file.unity_version

    Dirs.Ensure.temp_dir()
    so_path = TEMP_DIR / "libil2cpp.so"
    dat_path = TEMP_DIR / "global-metadata.dat"
    apk.dump_file("lib/arm64-v8a/libil2cpp.so", so_path)
    apk.dump_file("assets/bin/Data/Managed/Metadata/global-metadata.dat", dat_path)

    typetree = Dump(unity_version, so_path, dat_path).typetree_json()

    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        data = obj.read(check_read=False)
        script_name = data.m_Script.read().m_ClassName

        if script_name == "GameInformation":
            script_data = obj.read_typetree(typetree.get(script_name))
        elif script_name == "GetCollectionControl":
            script_data = obj.read_typetree(typetree.get(script_name), True)
        elif script_name == "TipsProvider":
            script_data = obj.read_typetree(typetree.get(script_name), True)
        # elif script_name == "SEPlayer":
        #     script_data = obj.read_typetree(typetree.get(script_name))
        else:
            continue
