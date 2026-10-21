from __future__ import annotations
import argparse
from .config import load_suite

def main():
    parser=argparse.ArgumentParser(description="Auditable quality-constrained numerical data acquisition")
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("preflight","train","tune","run"):
        p=sub.add_parser(name)
        p.add_argument("--suite",required=True)
        p.add_argument("--data-root")
        if name=="preflight": p.add_argument("--metadata-only",action="store_true",help="Explicit reduced hash scope; unsuitable for final release manifests")
        if name=="tune": p.add_argument("--freeze-output",required=True)
        if name=="run":
            p.add_argument("--protocol")
            p.add_argument("--resume",action="store_true")
    for name in ("aggregate","export-tex"):
        p=sub.add_parser(name); p.add_argument("--manifest",required=True); p.add_argument("--output",required=name=="export-tex")
    args=parser.parse_args()
    if args.command in ("aggregate","export-tex"):
        from .artifacts import aggregate,export_tex
        result=aggregate(args.manifest,args.output) if args.command=="aggregate" else export_tex(args.manifest,args.output)
    else:
        from . import workflows
        suite=load_suite(args.suite)
        if args.command=="preflight": result=workflows.preflight(suite,args.data_root,not args.metadata_only)
        elif args.command=="train": result=workflows.train(suite,args.data_root)
        elif args.command=="tune": result=workflows.tune(suite,args.freeze_output,args.data_root)
        else: result=workflows.run(suite,args.protocol,args.data_root,args.resume)
    print(result)

if __name__=="__main__": main()
