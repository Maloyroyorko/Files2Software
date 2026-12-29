"""Interactive Mac-side build runner for non-secret Windows handoffs."""
import argparse
from pathlib import Path
from desktop.core.ownership import OwnershipSession, PATH
from engines.ios.exporter import read_handoff
from engines.ios.builder import build_ios,check_xcode,IOSSigning

def main():
    parser=argparse.ArgumentParser(description="Web2Native Studio — owner-controlled macOS build")
    parser.add_argument("handoff",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--mode",choices=["simulator","distribution"],default="simulator")
    parser.add_argument("--team")
    parser.add_argument("--style",choices=["automatic","manual"],default="automatic")
    parser.add_argument("--profile",default="")
    parser.add_argument("--certificate",default="Apple Distribution")
    args=parser.parse_args()
    try:
        project=read_handoff(args.handoff)
        check_xcode()
        signing=None if args.mode=="simulator" else IOSSigning(args.team or "",args.style,args.profile,args.certificate)
        if args.mode=="simulator" and (args.team or args.profile or args.style!="automatic"):
            raise ValueError("Signing settings are only for distribution builds")
        proof=OwnershipSession.start(project.config)
        print("Confirm you are authorized to package these sites. Put the following token at EVERY URL as direct HTTPS text/plain:")
        for domain in proof.domains:print("https://"+domain+PATH)
        print("Token: "+proof.token)
        if input("Type VERIFY when ready (15-minute limit): ").strip()!="VERIFY":
            raise ValueError("Cancelled; no build performed")
        proof.verify()
        result=build_ios(project,proof,args.destination,signing=signing)
        print("Verified output:",result["mode"],args.destination)
        return 0
    except (ValueError,RuntimeError,OSError,EOFError,KeyboardInterrupt) as exc:
        print("Build stopped:",str(exc))
        return 2

if __name__=="__main__":raise SystemExit(main())
