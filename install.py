#!/usr/bin/env python3
"""Optional skill registration. No packages, configuration edits or network requests."""
import argparse
from pathlib import Path
import shutil


def main():
    parser = argparse.ArgumentParser(description='将 glaxnimate 加入 Codex 的用户技能目录，保留已有文件。')
    parser.add_argument('--copy',action='store_true',help='复制 Skill，默认仅创建指向本包的符号链接')
    parser.add_argument('--skills-dir',type=Path,default=Path.home()/'.agents'/'skills',help='自定义技能目录')
    args = parser.parse_args()
    source = Path(__file__).resolve().parent/'glaxnimate'
    if not all((source/name).is_file() for name in ('SKILL.md','scripts/ani.py','assets/lottie_light.min.js')):
        parser.error('请解压完整的 GenerateAni 文件夹。')
    dest = args.skills_dir.expanduser().absolute()/'glaxnimate'
    if dest.is_symlink() and dest.resolve()==source:
        print('已链接',dest)
        return
    if dest.exists() or dest.is_symlink():
        parser.error('已存在同名文件或目录，未覆盖 '+str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    if args.copy:
        shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__','.DS_Store','*.pyc'))
    else:
        try:
            dest.symlink_to(source,target_is_directory=True)
        except OSError as exc:
            parser.error('无法创建链接。可尝试 --copy。'+str(exc))
    print('已安装',dest)
    print('在 Codex 中使用 $glaxnimate。若未显示，请重启 Codex。')


if __name__=='__main__':
    main()
