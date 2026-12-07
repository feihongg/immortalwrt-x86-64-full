# Render the managed prefix in the TOP-LEVEL routing block only.
# Quoted regexes, escaped quotes, comments and nested DNS routing are ignored
# when tracking braces. A malformed/missing/duplicate routing block fails closed.
function masked(s,    i,c,out) {
    out=""
    for (i=1; i<=length(s); i++) {
        c=substr(s,i,1)
        if (quote!="") {
            out=out " "
            if (escape) escape=0
            else if (c=="\\") escape=1
            else if (c==quote) quote=""
        } else if (c=="#") {
            while (length(out)<length(s)) out=out " "
            break
        } else if (c=="\"" || c==sprintf("%c",39)) {
            quote=c; out=out " "
        } else out=out c
    }
    return out
}
function prefix() {
    print "    # local-build:management-begin"
    print "    # Keep management native in Rule/Global modes; DNS stays intercepted."
    print "    dip(10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, fc00::/7, fe80::/10) && !dport(53) -> direct(must)"
    if (addresses!="") print "    dip(" addresses ") && !dport(53) -> direct(must)"
    print "    pname(dnsmasq) && l4proto(tcp, udp) && dport(53) -> direct(must)"
    print "    # local-build:management-end"
}
/^[ \t]*# local-build:management-begin[ \t]*$/ { if (skip) bad=1; skip=1; next }
/^[ \t]*# local-build:management-end[ \t]*$/ { if (!skip) bad=1; skip=0; next }
skip { next }
{
    line=$0; code=masked(line)
    if (depth==0 && code ~ /^[ \t]*routing[ \t]*\{/) {
        found++
        opening=index(code,"{")
        print substr(line,1,opening)
        prefix()
        rest=substr(line,opening+1)
        if (rest ~ /[^ \t]/) print rest
    } else print line
    for (j=1;j<=length(code);j++) {
        c=substr(code,j,1)
        if (c=="{") depth++
        else if (c=="}") { depth--; if (depth<0) bad=1 }
    }
}
END { if (found!=1 || depth!=0 || quote!="" || skip || bad) exit 42 }
