"""Kaggle runner — SINH TỰ ĐỘNG bởi scripts/build_kaggle_script.py. KHÔNG SỬA TAY.

Commit nguồn : no-git
Working tree : DIRTY — có thay đổi chưa commit
Entry        : scripts/run_features.py 
Chế độ       : GPU   pip: (không)
"""

import base64, hashlib, lzma, os, shutil, subprocess, sys
from pathlib import Path

SOURCE_COMMIT = "no-git"
SOURCE_DIRTY = True
ENTRY = 'scripts/run_features.py'
ENTRY_ARGS = []
NEED_GPU = True
PIP = []
REPO = Path("/kaggle/working/repo")

FILES = {
    "configs/e0_orbit.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;03e;!Ce3{o(e<-<7QYEDruXn=GMZ+w6x`3llKUq{ASSojRmVA<J}QHtLU^>!5X54!y4a0uzLM3kdLbf6{`8Pir=@R"
        "zW7Ba6PAy~74q!1=9n)o1?R7Ku~zXivZiRq=xy5q=b7?ksky}^5O<l9xe=6Tm8MFGR3Wol!VEP~BC$~2X5Js+)Uk10FF#IeA95f6d2a#sm-L~IOl?6{g~hgj"
        "tXuJ@_mL&sq{;SPhdvIUMr5_>9)0wXW3Ce1``AX$9_4u}kv`|5HVP{M=f5H>$AeXYQ}gs05&}*{(N-!L2}3)pth&?qS&VYuq}CMvd{Wb`)!}hypwlPE{}>36"
        "+bbqY0;FO}ouGkC7@G!0tP*oT+Z$+b!`1l4?<p;NAb=hRO)65Hw1Dk!Y=}@V?$TV&XP1z>HrtET`1B>BgzIZl{<~f3Bn&(H5G^fhz$s`8<$C-Rj(YciB$ERu"
        "BWv=ajM|*vo-y5MS5h0jSOGDR&ZP$}KG`yJ|40hRRArD@EW_9ipT0=XZsj9!*xv*$V<^-GM7^iuOKw}oz#?zTz_n-k*=6Z)zs=88KS-1cTKo>kXg48yt^GDV"
        "bl%XN&l2q6wh0$w*SBV3B3$_~$0RE1siGBXvQ*})CPvlL(_lTL5F^bwaMwsrt|FoSI^}bvVL`<8uaB7cMS&;Q`UeZ9aO&xaRoy$I1#IJ_ioG0cms3m)19y7O"
        "9*rq<UXx$YpoWQHo@0p!qI}Kj>VgsXuo1LQYyL0(`9AUV0YPh>6!+R4G?M+%wkGyo(QJWvN8oSof;HTyn$>nJkJ#X{iYZbg_#_C=&r9XB!*0R5L`6P~S-5O("
        ">RhU_%CS^W2${5h6FD*lZ~#TH_|7Og(sYu%d6AEjC%+=qAQAHeU^=afiOOy>I%Ai*aIVSuiHr>!5>VCLb)kceZibMO7UC=m>Fc@1BV<^VdMgtpZ4e+xOtE?B"
        "8k1h~sklE5`tRO|K-h+#NklOtuLL9Ru6SSi{#7d?a+Ht!_TP<!Z>`+AGFmmO^oCFZyq7@Yz5{1l`GIM$8iKXzTH-f@$u;l6vsl>t=4I9x*JM)9h6%G&&BymA"
        "_po@R&<nmCUe3%fZu;ff#A}g9!x2ECH^Ds;KOYh+mr1T~T8O`^ivmUQ4ghk&!@^rn9MOw(EE;O+3p1H+M2@&8Brv?^!!*2|u(|;%BrAR`OoqJ&dyF!Mv)3D|"
        "wlSQ-D)cRAan;B-Nyw<(v^{1y7GBH-DcZW3fo2>400000PQ>cY#DgmV00G?xwF>|Mbyh6-vBYQl0ssI200dcD"
    ),
    "configs/e1_models.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5-~tl?r(FOto(e<-<7QYEDruXn=GP=6c&_@4xFmkfqsOQ+j1aLl#tL4FAEkOJm8!clf=KACu45eV0DP6G1MXFzEaG(Y"
        "mYN=p-^^WyhRUQ`wYvIm1vbS!a@UV88RALqf5v&A3u6_2yIJXSM>B<!J2m!08`n6gy&v&<HE1F@wN!2aP6Y+IzKuxUZ}r88xleH#4@>C`7_QtT)9L@Mbwst4"
        "(_{99vV%9MKU`<f$eCvJdocd{xB_`-)oYOWRB_*N$wzcrv@J}kjc}KAOk&4pN=;0!cnKY+3gJ{?viwc4LNo`o#9vFQpfC|KWVn>nJ)4=SY5?WDGz~<sKEOFs"
        "*~wKTXJj+IXtT3(x6S@Xx(&+O@GV^@+|}>id-DlOMjp+03zQWApS|(=3IEZu)vM@sq}ea}{c%t^{$6bdt_(fX<MIr=9KIzofbq(D+5!FyLfV|C)yFihEXk{c"
        "3k^^{QsPvK|0jycetdr2bvJ}T8|=_ugxV>TulrX6SC=@E7<i5gO7_e$51F$47~O4uzMKe6D+VVz+{io*4cH_SWB>pF|JE!RSm!_X00F}Tlmq|(I2@uTvBYQl"
        "0ssI200dcD"
    ),
    "configs/e2_algos.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5-~?d;23-I$o(e<-<7QYEDruXn=GTRQ5`K9oaO-J1v<gS#R7(1AS}Pqvh+X`Ad#m9*lKicB#F^GEHz{tuDGk)x3`E&z"
        "_)mzPql%Be<U`->U*Hu*mzYy4jO^m313cKl#6#~oTN_v1K9*qMc{{8T&tS?<(bt$eG*7(D49$d!XdMI#g*HD}=AU+6QR_UR?_>S$&V@*&O0)JsTTDoT)i$Fq"
        "0NX#nbm{b9oFrH6p4XfuFrwt?mwrXY*Q0NQ{{e3BX#mn|allKa$8dbWy1usVmFCKIxYuRSEo9?ap=ej5OQopm3FvYH57)Zz+MUYYbWf{_0Y$w}U4AH>?>W|p"
        "Qd?Q($^|+`(Y~*HV;14<$tw!Zu=^!fmv;>P@1$yqYG121y+}j9^w#+doqK;g_`yjYV^oP@uUmyPRI{g#S$GCO1^n1{W?eQDd)jr<#%u(H>>LA9&aeBSC<bXX"
        "#1)w*KG;{G0Y;t^9&^ldkJRMvq3P{;+(@s^VfcfF<#P6$<jX)hU=rAxNaWQi-evK4N=(7j5+*vFLv!XrC2I^KnxP9@KXE+^`A6kyoX{cZwQ#?*Xn+S@_Pa-S"
        "GkE2Mk!cr7zp>I(v@2Cfh|Z98I9olKiEUu#bgNCg&P^$wRV7MP&xetrlfOH_ZUQIx@{>^cW`DDjbo&`}8!Tx|00000&-Hmy-K64F00E)|;s^i$^BQCjvBYQl"
        "0ssI200dcD"
    ),
    "configs/e3_sched.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0?3`m0bWbo(e<-<7QYEDruXn=GW%nDhLPp5;7O1$bKXrwajLDhY`DLSV76G`L>Z~?qQj`s=x|#gkv*_-*IASjIGoQ"
        "oR2v!;1ab3yC?S=@UvWdcW;}t9?BD1L`xPCGh0$=R>nPWj&Etc0fJ$O%w0$NCx^NMOz*nQye;F7UQ2Uv=1cT$cRXuxGY=La-Kcs}G_Y)vwk!_U;IDC{5e1d!"
        "1C<vI6e<G*Mc;cU<hi_H+){@tgUMUihVBYdR|(z7mOlI-{X_p)6K!w9`7hIGC$XtX#X_4LMb@#K&Rm~$OHPw8PAgNDiJ21|g0&?d#seBipK5K1bW)n$ceI@)"
        "+mHIalc<gJx42;2GiTB}^D(_KppBUw2PK1lc1z$Pgbt$sJk_GnTvkHTZ6oowtRnT!Acb6OyOq~RpY{y*Zb+Gh=vxcpm5e7WNu0vd(*M_f`O=;LRqmwolft9t"
        "!{JYaQO!@J*3qLSAOor8zBlzCWf;u%tn(cI_kaH_9k`0lY%P4RZ%59Qn}J4wG>Ei;7>Dj?yp%#qVUNmexCN-$-Q!qj+{nkLc=5i0CN6XCIb;)EXMN!9D95z^"
        "E8J&#WdU<Jk&1#R)?=>=*p=DYnm<-w_e9(_v#x6?0|@{lqBgg8Sk&w@Up?mdP}`se!Iaw$d#n1{3N|P(>Zoj9`NjXK8Yb(<WxPnZso+inNxCp}gH+MdG-fM4"
        "oCrG0K;gA?t%vE^3B3f&r~_QT61nkL82{iOF5*xrT}6d4Uo1n@D}U&D`wadf*y|SzaFDUfZw1)O$(2Mc++*P4@g7Ji@aCzlj^SXl14@Sp9J!?@i_1H}vzxnt"
        "Fy9^B$q@}JT}E2*t6ObGHnx(@VTEAj=o3pcz5TI6&)JjAe_HTu<TnM%-<LqwFwO;WaiLtVwzPX?)vgH*h8ci|#+zah^84=7eWv$VQp9;Ng{lS-FYqi5=@2g("
        "w!$vWYpyfdGgaOXM=lk>X&poZ8M94lS_WrZlG?7aWhP+#s?ndE8tvmWAEAEHj$=^-E8$73pp@+7D!=TaAvi2!l7C@eP3up5Xd8|pGkyglIl-1{L;i(Ym32V$"
        "xJY*@bgrQfzmhz7Dg;q{tuN1}7@@CSad4^QqqV(i%wvqZ2}cQ}UZH@+f_!(uQI;U~u7rlM>}LDwr50s3Z?qe(v8sU}nZ^AxQ^cZa`&+H000000g*GIv1N(^{"
        "00FTFwHp8cBsx5rvBYQl0ssI200dcD"
    ),
    "configs/e4_noniid.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0GWA;#~kTo(e<-<7QYEDruXn=GaI*mVu65n?OR(;sEs~L3Rrc;p>;=%7y{QGCsBmmc(FeMC%0C9ESid*Io|7>7avA"
        "$F&}u$5VJQXhX$mSu!x>Pz?VHbhxWA8aAy+HaY#te89bODL&KLeB~D-WMKhYSB6(hji#x8GQKe7uhO?V+Ukonq)X&@$-GBf2S_y*T04l|D(=N;F~ub_BM$D7"
        "9s3B6^^=$`nbHQ_0szLlGIe+7)T(l|uxc$x)znWnlG!N!2LMsBK-NN3wrB!DNSL<xDI#oZa~?jnFWLA!X1p5$xPD~eVox+y8Z1Q)ymFrefT@i=khKW5A~7u%"
        "8o<$&C(wS3wF!z-YN&wYw{<0La79_Qlt^Yf#cWkGE6$~&%`<$2?7v>XCc^fFB%$gt&*`$kJq<MZ*&l9zNWUz(Ib%Gx7@5WX<D?kw21fJ2f`Dh(z-!qAMgx@X"
        "Y89N+L8fU6T!RV=zV_4?h(0#{__@3S>ON#GVblDK#h?skxozpB>jF~e#?vdK0@$_N>^M{Q3#o)wh!PHPl`q@$@i=Q=86~%aH4sVliQ~4@+<~?vAr$$*K{1D!"
        "NNYf7|C@ejd)7jn2#fVf$}mZHM`xb_9?ux9Rj;MzY>H)u;#;T!!t7YZ;F^ecX!>rP;G6*Z#L`2#uGcAklVvvv$({?VA-`<)&EOEI1*_3kjq&$Y+iKsfz3Q3S"
        "(KAr|khrCS7V6N%LwQ|voI1`3ogFxhJ{H^hx8}8ExKbt{tdD9T#{vNl4F&<;WX$SNO=!NF=RpmrxhePe+GYIx^aV|`3(EQ^5N1Z&?x4WTguSy{gmJD@fn}_`"
        "?{|fFS-fR+n`3F_hVcQiFHcam-kthA5CgLa$^6-$V4Tu0qDLjgA-<2{3rCu95mGCDPCbP3r}(dgL1(GM0>u_o$1wQr4yK%<cC$9RCKY2YWj9&(Gb@m6yNWwS"
        "AOHXWhS}Y@Np!MS00I65p$-55u5e`AvBYQl0ssI200dcD"
    ),
    "configs/e5_controls.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0H$nvt0l(o(e<-<7QYEDruXn=Gdv4PLbXSvo(hQ_*)R|iD)uHPj@K14PsP$my(WfUL_sL3HmM<h)HE1OXv4vNN3+D"
        "Z9q$MKd4?5Ckv-6EJD|#Hpv(efZ&biA7Kuu+eC}iin45KqOeQ45ROhbmHN&Pb}b5CYF6Y>;|1@Wq}_p><RnDhB3?T?k9Z#(G_N=tl85#HGoHd^9I8+AhQxaQ"
        "R`|@niI3Us1U&}b2-(z{L7hn%pL|z9_kW1W!Is>QsB{QSm{(0Wh)baK&gyV(2nNU1R9#D4$9aGWXqk;H`ZvG}9_lz5L{5NNofr1<B|_REKOF2UcH+qoj3>8!"
        "&!CP=yvbCF(pJR2PF~*JR4W)==x(#Pvz+?0YtPjqq5CYhV{@_#f@8J}yxXK4BE+~AalG3RVESx{qGFkW{ms4ZU4m1S+`SMpO6xk_SiOql%CYHOvY2UmNG3W+"
        "We@KIvAU~%Jn=y$RmEl?#4gE~Lo~255iv8k(Md2`wN#l~{5~Fw&5ht}$=-)e?nCHNTMWN280>e+2`HH%l#MwzB&RfENykYqqXA$r9zmx%0lL;ge8|?@vi~NA"
        "Vm@yt<f(u3MW+|J^5S1Ra6>8Z^tD|BhBlM9EqHpX8XggA@n>o#p}X+Rfq;NdJc<!FXm=A&E+gAPxXIMk6KW0K(p-kzRPEkUNCOoC)<4&`No89^P~4IPU5iq_"
        "2`$%p5aW8caDcOYnc93P&wCuK6*UiF^2|cSjc6`5!S<bPva8r&SZk;K)3fJ0^oG(b2@E)ca&6Li0@kN3n+RC?e(w6MlL{w->JUvz#qlg2o{A*}u{<d)ubm;t"
        "ZmU0xInbPILWSMGIFU6_FQhNFO!&(>LHOw-)@ys`&8{-+c6Rx3Ar(_xRq)L6d({8{SvPjJMei9N00GYh$PNGiFC1)AvBYQl0ssI200dcD"
    ),
    "configs/feat.yaml": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5-~nj?5M2N=o(e<-<7QYEDruXn=bCZ1c4fc@*WI7Jj&u7KTsW+;{|gQgI`)frq_0N%JKqje5C%3^GjpC!`UHu>P`^O6"
        "(CyWB*!D{<A^_kw{qTX?Ro{<3u|p*rJx4y+R^f_nCS}q@ASV+lHsfpr;izKuyV(b`=gra}F}ej%T9ECAge>|W8|7`|S3b!sy%Qw>?v>lbYhhOI)mbE^5QnlL"
        ">4`RP>{9D=H_^5+v0R&SBgw-z9oo?D60MpXY#9^x<2cx2u_r-fC%T=M?G|skAk#(`p%II;H&n;OA5H^$6`oUF_v2@5(FXMM$L^4EK>^a|BR7|{<*O_)wp+zI"
        "^5!rnmdhCNBe>X99P-lua>ey#-ZB<+00FE5>H+`&8Y2yDvBYQl0ssI200dcD"
    ),
    "data/tle/planet_20260917.json": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5-~k)}<6Qtff`AtsD-frn4^FmbHQRU`Y-BRxLC-=IJ_<h{(;i7eZH2tdV`%~Hw&kFP!~IM$aZzcT`~<bIf?#gm&THi!"
        "W#@)>*+hYpZ;{8czBDr}w2-@dNfAj%S`=XXK;r?$ndoqQsE>2<8cpu$I)O^QrfB*g9BV14DowE`MUXP%8p(oIuNvcKk0wZPS#91cDb(WkktP((jWR*H!3o`y"
        "<A6HitJf$F496(^&-iNEyUT&<2@lj@t4+V!=OdovSP1TL6(@FG3c(A+qQ0wV1vG~zJ-iwWK&2FBut&v8m0$n>lhsKXtIY;f00I92odN&=w!2?evBYQl0ssI2"
        "00dcD"
    ),
    "data/tle/planet_20260917.txt": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;6>RI!(9L=lE-+(m=uUCC8ge})tk(I6Fa1GAzi72U-pGw*of~qDNsv?L5;>)aQ9-bzfAqrx^2&K5daXD&Kx-r1w1Yk"
        "AEXIe@pW1J)s?1E!G4;o&mWnnuG_}5E!0dj`)JiPNxFLp<57<Z1rc^94fG(rXpvNThw41qW*h-V)&x5P&Zcc&Q#2cUSXP@<Bq##l2|&poH7vPvPhFzZU>@PV"
        "8bhm>6uw78jlZU54PGV|RSnjA0ZRj(mAU-Oy$rkqP}&Xt)M`klJ(Y1{&fb`X$3J8KP;#^CQxnJHs6SeGwD;xR@qzOsID+%Y<XNEnqH6wI1OK^ak30468Q1~N"
        "Az9M;J*()Vu>NJ_)lMJ_qgv_uduXZ5_7q~K+(bFw&ix56HpVPAjJ_d3y=5^_lR074Y!}oS*5{jwLdd!}f{fe$5;;@B(B8w`Ext+x>{Xx9GjG<GGo=9-)v;=O"
        "it|3tUf__FT!v{5<x-5cRgB$x*JhZu3N1k*(1e}f>tq=wz5flkd)3+sF`#Wkn7&Hf9!0b|u?z&?0laRhE?j6yuUZ%}`XhB;9M6<+=S}!@0U7m*R^{>!@0S$x"
        "iV3vismVb#HVQ;}vXB&2GCCf=0F%UN(}>S!+DcDR&e9-(^b=T>3A*cxP(pix7f9%u4K#uKikCPqIJOU?1C>+<QEPm&7s*cV_|0szTx7ooEG?ufd=g{LLz24l"
        "d%~qm?=%19COBTBxB34w8eV3G*Wx1(Y))C|>KI0I>{ZVjCycv7!}I%+A_pvxFe(hFf-=+#@UTU?9((MtUnMZ%c&wGgl?|wE)FygFCP)a>oNdmCYZFwS)ijd8"
        "mlu*Q;g@@O(wEIFGGXp?6#1fAde#ji1&2SJ+5gF7UrsKJa6LCVFbm$^HOOY&?s4C8UO)X#(ifFs7vgLuTL$-~9cn1=zfY>lUSnygsIgH$+;6~i0!Lvy5&C33"
        "6=i*fDtQ<<blth*IEMPTJ{+gGd1ER(Bv}3a6+WqX61PhLY@i~nN;^7Liv*yrn8mGZMJlD-AMzo=uI$xrW6{KV%@JfuVPQD0=x5ykjKe7h<LZbR<$f`KC;2jX"
        "EpVlr7V0`H@7o*fWe#P87-el+7UP3N5&$(K4%S^-)0=C6D?Yw**Q(kGWjA66rv|9A4lnGHeecc|CVQ#C&pmeS8hG2#jbdP!Acr=+dl@zc?f*1z9^?e3D;9uO"
        "FjfLIOR9#ao2+~_(rtZPo*~rnTeEL{QTu}%+0<=h6*YKlZ4wJQkqSm32{AEDmElk{5`V*AM4X6RZCQ`t3F;>)2fgy?LsxD$YnByC`ZMu6Z{pZUObyiMTExT`"
        "(M`Z+oq4jR7fi}eE~BNRCS0y@&V)uXbot9oc=9};)=Guhi#8FBFmP8JO=Qr^278rpENd;tzW0JwPRV_2JVjC<4~$Ht^ow>nhsSEjg~e6WC>KLtiq9@M$sb2!"
        "qV@8+#Q>TsH{*HHtFZm#@NY9<>=Z-=(DZCnr-Q!!H3^w(w#1s2P*1>fAyik{&@8}b$v%M<UIo6oNkQK;>LpWfJEN?h50pFrp)CuCEYVR6mI3}D1>>aPw#|L5"
        "M|0mJ6TCjrlq&Lx1>WHUseFW)R;QToAZy!X#okdWa(Y_ip{Z3{Iaz9!IQfO>tOwtn9nyja<A(eX1K`t1io-sx!?aCWWUsc2fewH1hCqK7jHK60Ymj3?N1jJW"
        "SfRX65v-Sk+DRhO-2{V#Jg`K&@=0(hZJ<Vn4d-<^H5OBmH-JMF2;H0NZC{E=;^mQn=XTQ7OGq_A;#v#gr3PaTnn{zxbLl$IE><qx!H^pm);cYHy63p>?w|@8"
        "QxeuKWdGh%P=e4vH(;oy7}hHFUGiu<%@V`tD{wJ#*z#^8({%FJFB|di5!GRv(Z9$B^5vS&h581z;H=Z8WKL4)kj6}@7QJUPLEb(O*51F((}&Xx;drIpkuXQ}"
        "09c!?0IlabFNi<y(?mrnv6;@g4l6ZRFt5QL=_ruEW639GwRmz}{80OuP9&^RJ+Ih7wB3*9BI$j29W2bSgzL8XHgbw*il!#|R1nwB2-@Iv^LcIxVwpy&ZoU{5"
        "?7j55#NwC3oqJS3*yo@HZ)WQ1l96SpA1@xni;l}_;KxJsm*d54FD^!QG)=EujNh!o%}C{Ch#TKYMNET*lg>Vy^wM87r0GSU9Bhw$49?xot)#48w?@Tv2TIj`"
        "7jVmHbV`Nuzpd|-*ys@y;HfY0Yw0;%>fCqpV1GzW`~blneXNZj#?H=6mIN~quibJ^%fM1D0SRn}^Dh<0sD+6NJw<&a*2X7f8+ZxF_tex!51~e?3o;q@q&wR*"
        "Dw%%rp14|+lR%k1jBM%6xm%WH7Gk2sCcmA%$w4@!F`v=-%48KuNVvCq+6&|)w&CHd=fBhjUS;5X*@GPuM~QGCn4Tfvj?fqL8=gXed#a~t@3OXddbf*0#<k?V"
        "N1cp5&K3YuA;?y@f2S?iaDrF9)2(s_epzQ-7Y~$8SBAGe&&2^Zo&TVaCR;zbwAOd`di>y#v2!M#6H|6%TyWCe76Cd53+;`-+HSa>JBpbqh_twM_W?Rx&Nq2&"
        "%y<~b9p!<M!yRF6GSAGjn+MfFebA-g2<(wz6@J+3bqB483L8Ihe72iTbccOfnlH#0!W5GQ{AaH!y@BeiLLez2Kna-lcFOM<hnWkE;sCmds)P={#?Y_;PX0ML"
        "55Cem?)3F795N{izM#rl|44DxNB!eWdvziIPUE#eeEv@`;>?o!9738jkfN2@7#Tl)SM?UMFC&{kC!RFC;CUFy%}^#lNK=`2-nB>V9^$E$DvXi1g6fH`17o22"
        "-K!V`cyC^6nm>V4MC7M9SmYv=I`5*fc_Z&ktpmm3P~cW~J1=)E{c4gE53ROtnTrU>#|1YA!@KB)w*5E8$JO9$67q`Z&UIBD{6N*4KXX=hq$E+DXPjQ{;Yd={"
        "gZYCS@h9H3kF~FW*24#wOT0gcG`XSZ+J?dAW^>qT=(H4hhWwDRv7?y^09VFi=Th-xf1I;{uqz4MUy=}sz;igwH0pPNqzH=U(5K$51bo!+g);tVca|0*vqqK+"
        "3&WrF*ka|SROFx+0|I92zL9=P@nxZxUf`f+I2+5<{fW79m!z8v=G|QqZMGUn^`9bAR@kryV}zYL=Yv=_XMaJfqD$WLZ|8+%FhCPVJFYQc1wwAaI7^#Z%3aUr"
        "QecFpV(BG7>gZtOYjx2XDy+}f2lxLS0`c>Ku5oTKB*jK-!<XLcNK>yOYyoVT65AlewxMvmfm~Xh7D5rnwgmF13ytl(S|r14u;b03%j)S_3~WKO2DiY<ZRG9M"
        "TPrCMkc^B7O50bHSfe9P)+und@;yXfNfeS!L)mc0_Eq!oNV{V}i5$AYJ<Jzn#(FHhT2cMxe_S6zMjLJ}p5yMxERuI(g&meU5bJ(+%u7tBA5y(Pdu+w%+gGa}"
        "!#l2IxEhu2BEkQ4hoQ)jtik_3wXEd}-R}!Hk*#$Y(iHfrjdOv64F<{cR5p){jB(z&3-%I3c2jhUi|m(VaA|!WLGVR4v{1(0FKm91HIIzlYPx}z2R9&dN8+`n"
        "z*a14%zXOZFW_4jIip@)92)w$7UpI0hu+}ZOxR=otjpT^aMt#^LRT2NtCM_krkzdvq*BoB`tlsxWL*Hv(oh0@TTt72Nz>=oZCRKAe@%Z}G}e*CIjy(S2npm1"
        "1r^~8J67YX)HZez9!eKCf&qI}esBZm<CYQFQRC~rp>b=uVj>#A0%M#vKRTBnA6s^pV4=H95Q(d-O%w8TAnI46zWge31D{~BC!^hol5Xr(h$aMeT?Bup@%4Y8"
        "&@z0bo|^2V`G(W~4Tl+X2<s3irGOhROg@*q#zsnI4AtT$)y`c7&;38#o>RHT)D+h6vGo@WuZ&JmC_C6g@#0GxVla+6#Or`fqQ)e_@xZ#5OH@$dru~&|hYPqc"
        "ax$ZZ5Yvoxj|`&nL@0TrW&GP`51g8zKJie;sU>T<B|qmgq1aF#MdeE-=d+i%HiYL0uBrYY!b$ORDD{61mmU|L1_|+SZl{hT6Zmu8V-`{qb?1Nm0C6HrFeb{n"
        "<h0AYlg2Ovf{v@Imch>}w~w&^*K7ewsz@J}^X$I;vlrXQknHdkW(2sf9>x>1;vyNPYbM*KMSG%eh`}$788{>xv6}*xOc;f}nWx^Fzk^rc3aXIFIvMUfFAe{{"
        "@L#Z4W=eH&Pe;==+c|B7Q6o`zwcnZBf1|6dXcpj)tSCqL6AvvX$P58%!i!FF&n1m{{(-Zh9WM-2amod6G?*=zISwBw=%$BD6vX0S<0l+;m+Y!gE{nuH9}&>$"
        "){tCg<-3>$WzP+j!EQmCf!um=3W_ayNz6`P=K7%19moIq(Az;mp))(7uv*Z%q}m+;lwE^Pgv@sV3ZlQ<C+`U?ky$qTuecDjYN!(U%4T!HB6IUuR{{4A8G5pY"
        "nqr#f*Re)3RMvlrldK&>$2?B5){A@eLh61;5)zPt5IMLk9~bteJo>&PK&HAxwEgP!g$5phT%dOSg_dnKal&UOf7j^Ef-e7U_rta7McFMRM0-DVUU=)UbBt3b"
        "6J^(?(3g2KmE(M-Kv*o|$L-)Dh#y&&kOirv+rCd1qefN$h3TySEX>{+&>&e!Let_gL6&gGUk!#7cAhv@7(;4FY}kt(jTAL{?)p$a?Z^F{-jb=TCp1Dcwn}T_"
        "V~D+>-jQ$_OE#<JOdH4jn07jtOs0^NE-UA;aV2E22a^Df!2hr|2;>kelqi11YCImO7KDys1_M-RPb*bEbB<c%z1vr+YG2VxkD4Hv%ewM1aT-bYT25?c|G&3*"
        "-4FOdA^8^U_SO`L6W_33n*Cg}*Ct5(*b-0>=*kkk3JR?fe*2Z$_iNd#h6FBDHOl{8_Q%~+FUa$O0Mi-(#cuq#%+MMJcJA(NrxI#b)X?0oh-viV-FEHTQ}LAP"
        "QXK7m8qG33Q@gv4u703i17Q^-<}j2mtoel1G*@hAvcqIOG%wp@C`v}h0deJ|gA;5y`#vpfV8})Nr=L{}Rm_jWdc#|EO8g-Mj&X*>dDC0%COyhvNPh+wlXeon"
        "bi^Xu90@|V_SrCM5r@k@)CArFe{3WcLPTg6h{LHc4x!_I@tE(U5O)g3NU6_Tbe{gK+I9U5yf%9EZeDyr{Jn?qQrHM4coZ#%6P?sYj8)J=9AK#sa1iCTHdPph"
        "rASLm+@<hrvB9u-=Tx&UIL(Ulw%;e%-RTZH7{n>1Yl+f%Vz!(~n!CqhUToZrEi}1DE3<vHhV6xo)QL3WpbJ@^g3c!F%)I&uX!oJGP#X>9HjURy`a5~nnv7u9"
        "mh3+FKA3|kD!Ag5Tm*T!xY|n+E8P8aG)}i_?uQ?q^m~iWyd4YOuoJhdo6Q{?{i<bd>hOHD=XbIRW}JX|j1gLwy%uiqehT|ak9EIsJVarWof0x7&HoDE#Q{0E"
        "f}7W{Z-g&Af1N20C8cIRo%~BavO|3X(!Akx{{X8sL((ZXQ`2A;ib*Xh@?kWbo@?9ObtV2FJk|z6$>2Cz=94)XU@Uw{7)#K;`q7k>0%zc7`}Vl>gSe4@)u={m"
        "j+%Es0S>*nI1`yiW0P7Wd1EwfAaOVNBXrVc?-9^arDk`Fs61{_$;W}^iVa%PSvHuj5U!ry>RYnlwde6iQLLajBQw)>_5}wanst^LAuQ3Txwz_hy2YrpE(oi-"
        "5m|hnNw;kM0W7BgAW6<!WIp1XdR;@c|JpJ}gb6<>QXF=_nwl*fJ%8)DWSwbp#b5CbE^-uo?@uqMKh%S5V|_l{s9sgw5AO7GLBOo=911={LUiD=;8sF(pd!K|"
        "D;S%zFCSC!)s}@z9YtiKBc(FJL7u>dmH&vlDOZO|WVvzCHOr;dnj4mGdoLAcbXyxq=FWW#+ZJ2&H_!C7zY0_VqQgRk^w@An`qL2V+*_Q>TngXI(A%bn)<NYk"
        "P%cf?1@3F|Xl`E=ZZE}ggkG2$rW*rqXlWPD`T|6D?~^w#X(OmXqik)BYR9uB3zqs1-l(L2XyL`?7D*igD!reAj1~F(gI<6%$pOFim%I|*)iLuaHKou_y@J17"
        "nFxwMwwRrhpmQu9+Pi?!NGkCA6z_1J<sFrp^MgHvuPY#fd*;F}1o^*|`$_BOCD>wceBA#oIX2ZzAF@sOu;vs?HGg6suQr9`ece&&Rf>b!YsveMU3<(*lq2W|"
        "ajf$(ISM7+=L@_Ma9w$E6YJV0P_XB)odTa(47h0s5dZ)H7YK+}H#q+500G}6+KT}Ijz*4@vBYQl0ssI200dcD"
    ),
    "scripts/run_features.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;2i=C$6WvsXbjB`71G??DWIjCWHU%WQH9nAW0HuZmkED<P+JpvsL(IRf|I;Yu&2zw_kHXR@$KCN8XTKp7t{c5hTR*a"
        "0ZgS4Qq`FCZ_{5wla`+8YZ5)IwOq639O;Q4zie&Mdp+MlOFH9xyW6A8a6THyvZ&(34?J)&6A7@0jp*~8b?V#^664`hb`Hf|q-hhb%{}cS@1MQCc{q<Ce8B6W"
        "$!Dl`ncbchtj)&zzqiWZeV!H9xOe`q0ivGuTGb|N6$+=(d?x?4E?3JrD@W*tp>N$kslV3XFLE!Gaah$vQ(VXYsDR*;x!O|8+?6$)i0-cws(^5IuskpWMlnk-"
        "eHG|?&DRx(v^D;a6W!u6hfm8*`$@-=BDZJTdgfQWsRB#qL`$>SLYLNkQJP5fvJ&F(!PMH2J;WYEb1C2o`MpH%y~82M_oM!wz4|SC+yXB^5i{Z@^5GD&wZCS;"
        "ol~(mCiUtuG1O{|s9mjl1sxp<PZF1`tiE0$Ozd{g*#rTWeb&?FKyb+~9que;A}4VNu{ds{u$C#tjk!qJwe<=snqX%`5gVDCwu2p8VT|Q9=94%ct-$y~YU=eT"
        "BSK!&OtD0;p1)wSG??j^UDG1}ibvRvrF?(069Tb-^CoVYA?ereSj4xg8xpI|?B#)_EE4ws@-jiIKl#WbrEYTNnlasgITE;Gbnc43cE9`TK6xw&aX<P0Dr}uo"
        "i7JpG8Hs}S|89WCY|(d;<n}cc*raZl5w;GXK_8r2aw_(088sEif;}@xaj;<aFc{#}U7~fpb}Azoqws}a!Hji_-xYk`sm2M;V)51pRGt|C8OzJBeIt0)$grtZ"
        "eCSEp&-x6c{PfaClWvR|9uI_g%1wsXfs?UW&<FX$mQs@LicO7ky3~ohqALK9OIzZ6G~?enn(l!tGzW(iOZtU#Mw~N{w<1QkYVQ13QcCjcUR^^?1|FJMQQrL*"
        "R=i&g-_jZaP^<3t|6Ylgy8*Rv{GtZ6+3GY89xh-lE_#4H*y3D)ondX>V&L?(k^TX%T_!!0_2gI-={r;lbZvqA{a*9ATfM_-Xc_7On+PvNTp~+qgUZ#w`1DTD"
        "UA-9ULMsgvko5B8exlHPM}Q)Vr`vWma!q-<{V$g-5v=wpn7hgR>*~mlc&)1Fn@i!7C=-I{__%J4e=?uf3G}yussYEk(h&L^@+s*KJmWlz<;56Iw9Eq_)`|s<"
        "Ln8T@7(kGG%N3=QLA2LGgUf~nc~NWBj&8ftb?WU6j+LpmJ;dtR;rMJ%(_H*eRWbOuPk^0r#8ZG^%^eT<B(sO*JZ_Q)e#f~CGG~lEb{J<MFm14+18lUI$p6#-"
        "G3;R$v6;iey1wUwUX;qr*R|B4kOjPPdQH49f5psV4P{DLN(R`F%&;zzzh3I#!e1Liau^<8pC2F+HW?<O-u<NyWIW}_UYXV3aT*eWU=N_Xfzu&o`ln6S4q<H>"
        "OAm+3*eTD4hBsorJ4T`io&3on_g{W}(`(P8G`GQbJNcug*B-T#5ubM;D}Cazqb}xaL=-Yss8_6_Z`f$t%70-`WB%7~v;M^~hYFrj2m8j<2~7tR;v-^T&0HH7"
        "Pzgz0ufw7;ELi%-)>_Rn0tlpt5Iv0}ZtQ!?J7cUW;l%+B0gZI?wo)TuSoIhHgF9b|GH?B@%dig+fLQs+Qbvi#8K^m*CZk%ordGU~2J$`imi$zR(H-_~NWR|j"
        "mhG<J&tah(Q<;b<^uu~S&_&kmr;m8|C8^q7IKfQP*^Tw5x|}vl=aGC@|14%lI&d!zxgzS8_QJh{96fXuW_^YID^vyazjCqYSGlsuLGe-hz}&H&G(eWnM~aN="
        "8c%VR3UAf-*`?q!pRBOM^F(h$`)u};V3~w{6BHelpGp%?QW|BbAiCeDFFqeEUPM^9cL>JRzX@Er_s`Dfye3IlEm(zy2CA95*_e02xaw102-@B+O~b3eit;_v"
        "o7jAxIIX~9c2tdHJe&-lG3%PuI=VcDspkWyxZd4pP`}>l$8*(?P5a?sqO$IKvtpUQ-S%7TfR^d^r6JZ$b0BAv9(fHwPY^3`qorMr(-Q9a`j(x*Ojl+D*GYoJ"
        "0ht-pActbk#eh5A*~K|Oo)|HJ{A>!|gHbdD<xit>4eL;v^DypWH!Uy@s;6waB3qx7Jcaf+lv97LG}|4CC(fVV4;oGzHIHltiN=zmBpZFMVOn(B5}ap1liD`{"
        "aia;hQIHWtl4(zlr{>rNd5onLm{-<9fj;|BI(ifI@br<YHlOlU+Rj!gptn{&r5Anf_@4SF40eIXHqOP0k})>r*v^EsGoBxOJp4YmMwBzsQzPeY4pc9+ljey$"
        "3c0!Bna%<exM&Af5<_vh=?cKyz%+6Yf_MwoWR50i;15s&x>>-dns~<a9V<Ki>z_7&`t0U3vLco=`rG<hws5g2oob)vCL(hwsDPb#I3;#Hd5U6r(&_AbZ9E|@"
        ">vafAjDx;7RS>AE2zFmoiDM=$-Yai<Y(c0H_ijQ)XzJ=zOMCEb$$9IaSr~6D-fdyR?<Ou7cN@1vW;>xWB|7{%#?jb1(;S#XCBbAgPe}x3*8drkL9{KrmE5!#"
        "q8f5Iz4Z3Rl1l^>-W~hNPs$qf-BoBRiE@=Le;LPY$D5_$j3B((`6p$!_m__xZw<U~yo7Lr|1$4-iW#dHOFdp;_{e|%w;>nZ4jRefMgS<TGmQ4Fn+h{Uz!MfY"
        "U{i?*ET%_fg!3989B=~tr6jGq{?|e#p1TGPA@SOP7xs;ecs!am*Vlp8<RQk?=8U`>q!dE!`T$o%K)0B+0C&!BpF-w=_DO-bGVvA%XDLIK!Jl9?{;Cd{#FfT7"
        "8ezoSvxpAK&B<wNV1x@AVP6eB`k!f{Zbj~qhQ}$)mQZ&KmG_)zw3r&ly0JUER3ORA9NYK<nJc<kI8NBv8jxm%Y+9sz;$@NvD&zfy-nWXYsOk++&|pk`3~iSt"
        "d`96AvgB{D&tMEsPaY^JKTe4*JUlXu;-_9<SYgu&tSl<f7R-zw;%<}E#utybi0rGU*z0wo5y;O36oE?8j`CY*B#Q6`MAZ-{Sremq!sdtNbkGh_pFmBV$_>?K"
        "1f@aL*s`2HSodqV+HyB`W-c(o7X(GhS3aT%8cNjP;MC4Wz1?(zsY%1IbTu`7Q#+i1sPe|fL2{HPc_L+*d{enW?j^@YLfutxbtSrWj-)XdkkJEEG;#GJkp2Em"
        ";Tf{v8*>yCcXF`-L1WTpgxEsbXS(?<$KwY*@e2IN%3%r_cNZ?T(#x(W1#}kmU3>@Wc9RM&@=iQGjmH|ICE!lGoVg*1YfPMAv@ewFvj!U9-r(x#EM#aHKps#-"
        "+)8L|r1<)3&0{dxaCpk62oUDTfse)zZZ~sZ09y|^4j7W2%Joh`vGE4^gFBV}e0r}t2{g(m$sgFC%amsD^oy0Siz~upGY}rRQFJ*$yc-NYMV>~UAiLo8kD!OZ"
        ")3LiD>D#{!G@eCSs#(P2o8f5<#8C#hbWA3ep6d(lp6e`w#4h1M1x_p|h*K6)GuyM;ntgJJ7QhLbT|K@kI<8cGz1airh~7YE$EI_k%cUfS|Kn`MaO*F$4AEAr"
        "37wf&Fc?!{ks@wRT6!|+&bwVs8cCOs_$gcJa+CBk`BP9@?N}y%R7YC4;Y{Ea%etkpJ;tHxAN}5qYlbfu#Yp#0)}-GN0G{vTpwOlUeVK&8rH20uy0y6Lhkskx"
        "LbHDgc~McX#o=@84Uql{_3AD*a@F&^94MIkPYK*7@I=%LF45pMr2U)S3J)Hkvm`I#bC#3{PgZBSoA20dwd&x1zz#`_XtT0HJ8;A6G_TBNZF`a;LaI_sAgD`_"
        "NwtO;ELXkj<_84fg7EP?oB)&6YH)2Tg-g`^ra1Vzbp$_0>8y}@I#Ci3`|j4!r%T<Vj(V}-!dTpU_3nGZ7}Zhj(9g1=Q@d<N=8AOp-RHuKOyAMru=Mz{6S{0&"
        "pf<TgrF6AyJ1*94&diqVDN8j*!UMx0eTOf(E_KciCC%Y}I%BeDy5b473F3azT$fNwiJc8os_&7h%>5dwsFAP9ZpX=9KZh{?2#$+`Y{h@zGyGfX&ejv6Yh-P!"
        "AwAu}BHece3JTA-UwBby<V`rLtu@$bAm%u4A_XK+;Mt9Ir^79cE*?Fo4+TX+vx(aVcWG)y)}wzi&MCKiA;`E~d}|g+DU?enQPr*sg*m5R@|0)FxLAXWigP4o"
        "-bE1?ppprT23W>03>Rk%YdDN%zc@ZRY?p{T7)um9q9Y`3(MA9ODC0;|3jp}?00H9}gE{~JkuhcHvBYQl0ssI200dcD"
    ),
    "scripts/run_orbit.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;1N&<ZCwBnXbnaJ2N`iE)FhA%2^$g12X$sy71@}XqEP`Nsg7>g1~0uuCKAu?`dM5YIvY*%a#A7QDQ5}?d<A`Y#}~({"
        "jgJ|nG2HB$qv|NF`bXYU&)dJv4I#B~XS3EJXSpQRh>>HEE{^xFhul1tE4`DvL8soN0ZXt^s|hwVH)w>bH$)r%f0)W7ua$09pYg*F7ajpFYRW>ND<YhhF`$0g"
        "`3I8r6L9Nu#OaPFbA<UOE%10QCTIMuzM7%Peda*cBoWw^wyw-0cQ>Hp#7h4c-lHC!Ta`!f2&mW2?jhlfH6e;U^zYIh{30ORbWQj|;W>A0#pio2V`27hvU-=g"
        "r!-6zXn|!^cSzCy)IykF9^~dPwDwKW*u)ni`t(ip8MaHa)Q(AZBn-T~Xc3H!-*UM>rA4pe{p7w=s=&9$2RGYkomV@T_PbU(@2!9zI=WdwIj|coi30q%&x~e1"
        "-KA(F)-7U9xpsd(1~T|pPJ=xlpGm|_0xdME8ol%LNutu9NMm?yV0QUC;wqtBlQ5$mw~sbxQ#@tH-L;l>x5`$>MXU_4^(nz@X65<V+zx<I52Uyvu+~KlyB!`~"
        "cqJI&&nF13?!R<Xn>-dNuJYoa63$oEnXf#oqs_j9$)xSuLRUr9yJXBR1zmpu?=co;;!q}t=9?$`tEvUV%UewC`glRDa$9QbaqLfRF`2v1Ahi_EYrRjwfmgVf"
        "1O*m4?dEbYSj(V5@4YS0JgE|+MK4(Z^-~p_GjeMaJ|Fl!!$R+Sva2P>5Gva^8<kWVEKco^_4ov(=HV68-?O6A9$W6Q7?K(wR3|<$QQ8N%3(M!B0#0_{B?PMo"
        "$t5S=E1hhh`4`X@e1Qf@U{?^VdE>WIGDRDyMaUDZklc(@g726`%_8h^=UQqOMynbY;_Z3!#!^AaL#jG!J>|E=eT&MfC}h!xU6MXg5>Fs7nlV+urZ>JU!z;a<"
        "v-w%olbXRmuG`6r3gbyOP*oPUvT>YkTWwXGa8g(6oVw>_HsMxv17C$wWPt5DKm~@BE~omnYDmp=lZM>?9xZI0Ni{Tw2Gba(G>8tv&q4`g!KfGM9}JSu`Lk$a"
        "3Ub4icL1plDMS5|vLCnEbIUEal*wWHtnnJTb{g3j;ir5mJS^B_0A%y48|UnwtB6^ejJC?7G8Zmcru|tbi0Qu!7&bC&R7!;<u(8bEQvVutV%&$glSouj_09X<"
        "K)a7Jf2K1h2lv)VDNl0s4fM9{*yFinnG$kPU&4_4VFuYPt?Ak&+X8<+<GKTL?WMZoeI36`uZ;%L0sV|xFcm^912k~bqa9NHXd>@M#&X2*7oHW!41QP|#KhMT"
        "bzGPLNts`rwYM8V#~cpG9aJxaygX)qK#(?GG%A2r;9^Tx!*}_wn|$Yfe~Y(KuV}ohN!XA-<WUl3K2|hwZo_8WJ+@{vTC{cRmf&o+KSjIjP5Mgrp>SA$QNXKw"
        "u^*>vKXe#vxHh3|!6;{QqgVk{YT629MO6qg|DGf)Kp5&c>j((Va8aSEUqu*PtfE_e9l^0OQ|0HK*>;N6cuBLUR<=&dyCA?_dfU-~Lqs$J0rT-fx?WqGxBFgK"
        "zdV%9EY<T+Qpth6GW|Y!_XAkDdhg+QsrSPaMZKRm^BVtO;|a~Vds-ExsBg<%4<?mJ-V}H0x5L7nSjtmWIWGO-b$jaR3v-Wyd0$-9+9YjH5AWCfMxOZaca{*z"
        "qHj(QUVqG%YmAn%Wpa3@u-w9<0nAxE_AZOMDeh<1^_hnPiV;uQ;lP+kUE{3p2071+drQTrdVfjxI370|9)TLDbwrOvY@aV?14iEpAy*fG7rpb>MRAU<`CIZA"
        "-ihS}2DCF4%IxAij#e^ETJF=o7~r`{w(QLf+U*i-yK)u##HJSVX#WU0sX2_kGq35#hG%0Egp7K|<^PL{iIm?qk%EJO^Y`M-TLRJ|`D(=5>R_$JbO(mB!Yix_"
        "u_RE;uYrEiV*TLnj)d$z-O!WBPp7O3AWDj_*iGpl4SJAy$;~CAvKVtX6WU~J(OV_0i`hZmNOJ4|Fiw+vET{?>&672OQ)&Jy2%`W?Rh#io4iceXaXoS=zoxY;"
        "e8*l~Kq2MZ@6n&M_L(n^?rnm1t;Ae{riwJF$`&h`zQlT4xom~`I?4FFi-jKHptDRUe`6m<$2<B^FT)_Oo^-X<6E-L3##HvQ5L{JJ>V0DY>M-gh<qDxU$$Lkm"
        "_z;dq{=~|#h_kq3Fq0q7EalE}Ex79WCRwDqLapH2Ik!H?bXlgH09Io55Vaui#e<Rg8;M+b-!$LntDZn_K?*FEvo$ex(?<+DzkOYgF%TX!$k<JEsSK@JB{fQ~"
        "m2pV4A~)Md+s{K?rA3El6tn}DttTnA+Ij62w?$}L0Wjvzo?};KcF~Lw5{FeF|3%5Am-2fgW(9iWUmC-ud=KAXF||r9y0h5e#7?!jktxMAKib!8NgRjt``CKK"
        "qlXT-+&YG-WtS_L00000qIN(ZiBe9P00D^)(INl<Zc3ZovBYQl0ssI200dcD"
    ),
    "src/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/compress/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/compress/codec.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;1JRWqg?<IXbjEfLpO-@Xac$Bn7x#+o&26{xGsS*C;n0A-EHYrTopphzn(wbP%`OIbECIG<aPfiRS+BZ)EVR4EH$#X"
        "yVPKDCu?u*ORZNI&uK748(;svKP<95nckHL<eYGD_D@gYGrVjiY)a0PD3(f&hB1dH8=KREhM6aEgNU%aZO$Ve&8j|uB`b-<lx@zs#N$?e-k4htnxNGY1T>s1"
        "a3mz^Z8*yYlD`YH&h&+e53!qI?kL|_KvGb?klJCJcP@hdS_F$p%P$VX`qja2uN&E)!lea(m0?ybZdMnt90e#TA#&FMDsn?0StjW>Y9Ve1jg}7i>fOOs<mtS#"
        "9*g0><@ym1{5vPWKT=wSQ);la7hV7nB}o)Lvv42qIZ_yQ^BBQcKg%5-oX1XobL@Og3GVrx4Xxt%0j<kuTKgSNMA!8SL%l3J_j+*n3>?W)h>AcM!X!$iSSbdo"
        "hk3c8gKXX^a%ktu$j;Vo-S#*I!vxTF;nKgkO>q?*g1E?_nqRuNSHApOA2=%BgR!EF05_cT)()JSaev04>(_Upyn0nQQL~oB07HP-1HRL~6Od9?{0~ew-=mX4"
        "!j)b|MHq{GjBaa}9Ad@6h_FSu9;tp7@D0++@6STTON^F0K5T~UUg``gw(Vwr=)YiuQvkkNSc(4nrEHb{-Oq?FaHF`2(xTS3{(fx{I0NpwMhJ{PcFY6BFPq7v"
        "sw!hq^2L<s?PQsFa<wdg@!m`Z+M&A>@E{QOW0p*o`ejzRQh<NFE3w3+T}dj7L`IjQApxi26KThv6i)0B&=su((#BFT{WhBANPWiNFIrSql*_Pu(#@a$Dlh82"
        "bTi0!BCS1m%1R+{WJLrib+>=#Qw=1kzSvHc{#$7MQR^!*q&u#C(Z3rZsL&sbgiI0AD!%Ub<O!Y|p_TVr0m&>92mJUqP77q4Zc`SOrGU7)OeQ^A&z{97)XP@J"
        "dxdrijCQO|bCEG8q9NqnG}lXX@oeqWp&?cK7``JRpA!zr2_a%zG}U93gkav=zCug3j1(jjb+l{YZixTSV8z+oT+UZXIx&rVGtW`m`_sU&4xDf_BRn=2Sl>T*"
        "DOzO};W;c3HJ}6dgB)xRBo{$zFZ*{S=j=XY?KEDy!|_t9M)fm;iBx#c-E0X+r^Fu$mJY97j*3|&!daHl9WP~1O8^^R60-dfeW$!3@fd8X|I$#>%YmqN=UVO)"
        ";Mc4QlKOLhwZ8sf7k*32O>J9JBzU7(_A2?}@>Eh9=U;dH`mBA2Wh2jUSfc=-++IOd6`ab?H$m$^@qOAeB`C_g`kF{q;wlkx9N4W!8NXk1z|m*cL>$E!b<+IC"
        "f*Vi}(y`Buf*;SsF_N(`2L8+9lSI~s?y%1;key|Zb4&mPj;32WB!b<a;*6yttSO$?mSv`hV&iOD2jv!ASVWHtdRP+g9VOj_obK56%Dw!j7W|W_j&)#D-QRQ6"
        "8}x5g1g3fO20azV>rKi?FEQ70PQd<oS3(ogWP$FdCX+yf=H-N*iG!Jjc$T#?i|3NwdOP@8obdOX(`9F-tnDbwpvkVT^Px#ImUQFu!$b9xU3H!uognk~y{Ar;"
        "K3T@qPQa8p5z0x|$JXdx^J#77bvc!3ETii_$10>FFNQ})p<UJTY2I%cfPvcY28`v*rY4LWWmdK*9?6-~{P1xmJ`_T?DYXz1gToETdQAlbMU>*M9|jnC;xx}K"
        "k7yr6PgoUyq0R-a^^fU{#_GUG7Ajlk-yQj1f77Bo1_oNR>b+?@NSpu@Kv-Ey!3?|6PzwQ|u3ji`;tIsMu$3g!();&WiqxtY9r#!Wwd1IVw-;BgS!;D1r{6WH"
        "P^)drCLc0o4S&(N0@sm^M6yiQWHw$(4}OA%I;8#p;3w}Q?v1EI8qH%90=YF4G+6F?&$>l86KIt<c|K>t$-WsVt_ozwym)|uLRD#_EfjkRrA+%6n8KS0Jat)6"
        "H*k(W>iy_o;I0vh$&lJ$znpi5IguiH5>PRaKklbL8imB0wWS@~IAVThY7r8Oc(A<!I(}qzvlrILs)$@2`+!JI8y2=2xSF0@p_useK~}y9%v_)kX^1WS9*ASR"
        "<EIMB!h)qcr<+OLal&UGI2W~eC^Wc5#9$KApKRzhV{Gk7r<(M+FvqfF7z-sU!N(g;<>+qFO;&f>LW4`!v<hW%j>^~hw-1;z)lR*DuwGkN{b2?lk9L(1gvs>)"
        "zLP&Z#5VuvY+(ykm42ock%xSo6=|B(^Fl?FpR^9t^uSDQ=u__d4y&#hxdjw>7MA*2r=@9w+ad77FaWFOY^k-R4Sh@6p630P2Vz5yE)6%aQ4J5=<x{!q()mQ)"
        "Y8t@zid6WR>V5XNm~bC<XRox`U9q;(%T92_10}_xRay@WKv+k(*K^dR?O+@*vjAHpX6@Tbe$Q|D=b&Ulrb$r0Vr$;5+zS^RALYq4aUzu?1HF10*ft8vsc3)D"
        "!4O0|Q~@x9Ef`#~30Trqgz`2X2K?VPzc(&|*+S2xFNd-@7oPu3Ubq_-m;lY5)G8wc7`!;vl7e*ingzmxQX~KX1o|x69SC?(00F-b(;)x=4A}RlvBYQl0ssI2"
        "00dcD"
    ),
    "src/compress/scheduler.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;13D~*<An;XbhYyw8((YbEeW|2{&RQ6u8Db_&Xl5aQkCu`J^{K9x%9Liu|gOo*W!Cs-{(Z-D#7ApFjGaGWUh2QjZyd"
        "G?xf$ta2r|P2SJ4_HBSJ5RcGFKh3e2$@4KQE5FfkZx{li_0K287=<a-`voq0WI|!xv-FRX=b3|)|M#_?p*5e_^W2n=ZvMr?ZSA53vy_jGU^FbCZw*|wb300Y"
        "?sCs)evqR#oFzfu4JqSc)pfv+uD|Ct!+5B$6!VD45Dqw$s$Lb$7`jRySZ3`(+^ZksmD;eyV^TpX)QecQBjDkSLWJ-ns*9B32B%r%s{IK-Kxs>c<Kr;b8G2vH"
        "s>UiJIP{0Dns=gBZv@D;&d$f58<|ED@_u~C2P@WfU9Ed$dYG{Lk;YTs6%YXRr52f!0qYnaQC<g_5G_LnM4Hj6S<B^XBZk%8@^kd2N}`eSC-P|upMIA9#D{Yj"
        "=)10ascUL(&nCw7`d4Sot-}EYX^rz|KbcWHmfjRY_nOf8qMZfAsyh9m3C#UsJX+R4L~oj<$3CitYaq27d1^Pk&A%lMHQSFww7yCJA|gm)_XbNOHA9N!@A0T-"
        "f7q62ln~!av4#IL5qb;!T!wUvSB+5W?e|QKM?i3R0;yxEF`Qa)Ae`+(cS})4WZ0Y(a|j^%#kNyL2xHs;DFQ^0Uu5H>?FotqFE6Xl%s@+f3hK?)$<YMA-npq`"
        "T*9WeVH4h>QtT+Wg8UXYucb~9rDg(aiW+awy@CL8FXne!cYYH0@X`Dtibyj?(N6lIw@?{9KYz0ItvhtRGv4|Wv@N`LH$*WJ37YSNNH;*SJ$Su4Z|Vh_HE|i*"
        "L_Q)%EwaHq=!Bt9E~XL(ohkL`+20}Imm5ARFz`IrN0`0)n_Kjew3%%0`pA)C;xIRXX3XeCZb8k7)Q27_rOL}>3)h*9xC}aRKPh+BU1^uNolG&pqc3_$@ykST"
        "l}PkXm2EC+>Sl&;>UU!fB1@jzPh0eVzb^9qDTpLu&k5)X<$|s?xr%>)7WjFvO9BD$H-l(~y@1yem6BHzRQ5S&8ipc)MLX(o+v@FPjo;9WrtNXMA;F;8xlR7?"
        "O!A%tZ6`dFi#bj5>RMl$>PF3kov4;I#)5?jOUi-UjH)qH<ltgzFo`$_dHX<5cwn?`6Mdes0_AoI2h11^bH%Q)!oo1zyqPej%FJ64mMjKxCq4pM6*osTVt$s)"
        "!&3|KU)7Fq^pio+fk*~U_jG(x?4PQOl#wfIV^J;2q}Y1+R6Fw#^jgI@Jg9vxl2e9uY}?oA4mb-w(6uPVfpE|`7y?q_tV=u<;d1mSWGwC8)c7fq5?#yY`N<DT"
        "jWL+jt0b=7;<U=*5$kFAM)RRnDFoxM0(%gmu)kht?hmqo4Ki?4V29=$^%3&_n2KVlWpCs)BAGjO$+QFtUk}Tb-+MHY1rgN~1qq&o!%MC!5=yu&Cy{&uZR7)w"
        "qiFYr5j|a_!)EJ70~A+l5@%#*<)euG=9Yw2dAYgboUT*U|5|zj<R4UxirUoD6ec9^m9_2X5lqwVaDGI#(OQ6o#&Qvlfsbs_qX$=@L-b_7@Fv5k?k6>^xkVbX"
        "duv2Ck?`PuANEOmJ{TrmPojZQ2YniMM6XtMcyXQpMfQDv3Z&RB-Lu{3Ch+L(+66f3=IJOWmQdJ;R01f*P5{U}d0bG9RpGv%xHrrK$wcnyw|`LuLHhifxGwhl"
        "*_quM8n#yaPcww{dO{ptIik6u+bv*lG0Lzhc9wkUtd%}IlbI4VItvu&*{(%>nH+jHi2Gs-+I(`Rb2iN%@osl`Kr|Z#H6e=smCk%dzm&rGJdp0MbDUm)NziUq"
        "&xGoBlSLz5J$UADy-!cqaR0cvlxOXv2}r~DVtvSRGL`C@JDVuCITi;)4YxtY8EM{!kC=F4I?6EmArSnFGU0luY4R5$wEk68l$B7nw^7JCbvMF100000!Qq(X"
        "?E5t|00H$2iyi;~Cek|HvBYQl0ssI200dcD"
    ),
    "src/data/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/data/eurosat.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0O-{n_U1AXbn!MBZwdxc_*GgGVp8w%}6cgOUH;fA-&L?r8c4F?Y<MH%s25D2RVF37T`F7z)Q;6JhB**Pkfqm0F}Hn"
        "od_<P@w%W9C%QmpFhOY#{@8N%?tKkKv$*HiWh|dtqmM+!)o-;rNSawUUD(H%p7Al@q$vR;cx@5-%_Y|Bbgj6FT>P-M=g6!i+>t4->qFPG-7SuE162<hwl(f1"
        "TcfgQ=)cg}_XKVykDNDje)vq=sx`xoC<2|{>~{|gI!q7Vm7ktxEG(x({-p5Q`O<^&uk0$*!8HT?=93x(y7X{NrbcV>*hm8{15ytrce97-KGPC@au|wxsd#0e"
        "79GGsR)?DUI5$s(Ekp|zr7>e;oc+Dd>>I3^ahl(cd&}g>)J7m7v4(7woT(Zbiq~)&eN|meDRh(7Vm9QMj9dH`X1FOa0MJCDR`mi&dn|<8;EjU1*wOGHl>(eC"
        "umjo1r%;RlQ{dL4@0;qpd+z%Y*KfgrLkV|+6k0@{Kv!RfvK5Pja(sqfr2d|eB_h3ZJ+Be>csvJ)1I5OM0jsW;c&sT@64abZE_d~wiT6%!(mIU1s*<g7qt%IN"
        "P*}Uhd)R5XB(gl<+ULO4Oh+min)9<3o_~V(61uP-FE@auoz)c&!61=GFkC76QSM`Ec~4D}Nfv<VMlPtu6V!taxDjI+iRgkwzBS;&nsy(jagmXpD25B&trs%Y"
        "dFGRmCBOOsS7CBYb$)Z;xTKPYu(Wvz{zsksdEOGiib_u_%FC5Y=aDY_U@4)4^;$-v;=PmG|9!o+vsMVoMzxx^qG3pWTe<1U5Xv*!{W@1O_2Kih0**wqP}oO>"
        "Yz&kLkV<>+K5FjY%z4`Jzz6@F7kI;eyRPEi#j`1)C_>dUA!<gUziP(<k<4|r$3`!9Jye$#<(nV6>5dVSDwn$t(uSA>cj9Pyaggy2HTPwe)}6)=lgL?>cKEl)"
        "Ap0W_uI0K1%3JDzIFf#}3lNJg{ecWxr)yYyG4(5^h%re{ZpsY5cOhE2nWF$$zg$wPq!xCvaqae+Xk#sz!EW#)v>YK$8^~~Ae+auo7%2IAYp_m_a3cIL#|EqD"
        "re->^Y7KG%TNkjRsNai%-|cX&OGobYuTweSFPoboX~wFF1n}FWTE=9*Ot}#0FYOT^*s~=p3z&E50Ydki9_3Vq2RhF+1Xp%_1+EvA?3qE{8)?L{G&G-@*88-W"
        "Gb#rp32Y{F*?d=7uuv!(hB5?$-7$?V<ETl`o?UgJp^@qFm!dbkKg`C7+a9lZueAeRt!mnw(7{w?rk4_X{hs9ELPEQ=R^ib$;#}lLSd%O_Fxl$wizl3UZbv!u"
        "cA8GDtr7Uxi?FvoC-ta&bm(JPKg1#10S=yJcN4X)_~2&5T>_Vvf6-Nt^^4U8sa~{Uk`2rcE`%JXhNdso=Y?9np+nqFA&I|HjViJqaf1yk?Pr3VBR`7NQH8W1"
        "tpVrDFTD}ig%=-5i=9~^<uD>@zbA!V=Jd!JWbGI%PBOPT)>rt;z9#LV+EF6z!(VevLtVNuSHJ)OaIn+kBaS9F00FlNkPrX>wb$%uvBYQl0ssI200dcD"
    ),
    "src/data/loader.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0B!ocU=GxXb+q#r3tb?P~m%GJ1YJR%k-iENM*i!ly&j^ST@!V8oI*wt&}dV!BVZ2g|<xR!;Kvw1e^ZzG)?H>nth-O"
        "`rY^__pClEdvf1;o+7n{5k0dK!5}KoXy%xT3dEXMQ>2vgTFP_ruLbyErI!Rd(39yvZ~?IO{L=HxHEqST#<4CGo}DT~Z?ry)e#jv|st%2>I29NC4Pikoc_*WP"
        "1Lxgn#@_G#>d(waE!%a_jXl(W*S$6RIFIH4#bzXWswM5g+nQu$X@WTa80GFJ3`2vl9br%Mvai8=lCa+83$ZMuk}Yp>{5O^A?_j~vbi$QVY!@Sj6{h2D>kXI}"
        "ZN(e1Om*gKOaut_xovngr{j*LZEq%D;wGNxePit7U|A<6)f8wP2w>V2=ko$9ahK@Mp}U}H_+tIS)4&G~VFn2A>2DCg6>nXSKc{Ir_R_t)N$B&1)I#5B_8Be0"
        "1Jff-xff@gS!v1FeZ*cXP>!r)|3AJ;)WL$TG_2J;$Zi3fCWVQ7Z~usT5ym1gB##fcL>4`M=36rB&+kx0rsMGv5YZciM9sz=?iRZ(?oj||L0~k+GAMy3DIr)T"
        "{M|l0GqgrWB(w+!i8snMn%dqPDotG97)kMNapC;b7y#8R`+jC+R?a6Tj5)m9bQ()>cp<|`f1Vw{Bg#SPLLi~{v#+Zf;?z8F96FU>^I<lJbx;B+(VB;`f_()8"
        "ouakZgocEo+2W6wL(t6QF|>5kvA=7M+Kk`^vm~?A*SB5?o=VcJUHUDx6Bm3;Fy3>uQalK0SNxhAWAB{$RIz4$suh5(beE^hEjYNsj*V9(_GqkGAr+$4V}-z-"
        "iEz=#|4+Gmq#2H-PQ!Gk5r?8N&n;m>;WF^NvPEAgkULYF8yL3~eoONddz7$6TFB#P#MYSy|BINw>Tmi9Qiwk<@c^6O8IH5H=6E!=AZ`84^~gNNGY5vZZvd(w"
        "F)iw2MI%GlUXBr8xf@;e7^rzoDcMvL$p^S*9#slL|Du}JJ`J3&9~y8zOiG%RZ8k3~2Ux3vxfblbZHGUSP{UUg+m&%rGsri8BTvOE7`dTD!VfLj>pvxD^4B)a"
        "x_qmn?$Zhm-Z+Bb=N9gZE)aX^tLlBhqA_j`;$DQSD)flCcRsN}02I!x+`A8CEKV?Q{r~^~*Y%eK3|VNR00EN+o(%v1<Y~aavBYQl0ssI200dcD"
    ),
    "src/data/partition.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0=KWL|p(8Xb=qyH4(T#RhG>YrwXtw(F}zN4x88P5LaKG=U1Z_>VZ%RoxZN**M<cLTNG+=zv*%5`3lUjpV%=TMhtd1"
        "BH{{>1~`O9CM6!sAcqVEc-UAW7Ct?Db~9pb`rkSwB-Ku_NC5wCSO!PZY@j@-akD2AKg0=uWTQ1-yzQYVp6k|WrD63l!d%uoIs;-<&|4QNB7Z1#uiN>aOqn3v"
        "0!)_m{q}hKT7y|S=qLXJmxcpn_0GE4Jo{paHPR0f_lZYR?6Ec~IbJZxtx-V!+;cC_^}r`5<~J8;&vEh9fp?Pm42djmwsl5^)C?6{AIG(qp@k4$@UM&BO7lLx"
        "4v|$qO`CSs;v3}TSQ0ziIcB+2$|0hJ`~iKp^AhfWIfz9VlgEt;iT9VI0r0U4D{^u4)+lo()+w!<niKwU@S$%Ku>xfu@2e~`1?^+~$KciPL!PSAllq-S*lo5@"
        "z-N)h-~3m{B8ES(B2>!x|4__Np0v4_1Kx%0Tz+c!!vz+ndK!X^YkB@eZrPeE^C%Uo(t_F=w!-K1doJI_Tb1~^;9=8oSyRX$>>rkM9lL=|i21(K8=Z8SO`M~$"
        "{}rRSEyuLnQzDaLZBC51urs}2L1N5%dUtI*jXFUCFwo+N<=iyt1ms?UQK+90sRy(s5*K~A^u;Ogniim2R9@S`(cx1zY@jc$Iyz-s_{`pf2!xNDH*`!NzxZ*l"
        "-yuYDAahSgCU42By)ENN0)I>5U%pyKzWiFp(gfttxO@wLOqe?BnjD(uGH4VV1)9rwUEhb0@rDu+#-*m{O#H&msl(J-ii-xr8-UUOGYLRg>>q3z<qk&2#5@-T"
        "j}9O})SNoHO_Vhe9o=_tcg+cdXiUC`JJH8S5iv_v{5ua?JwNl--#C8i39<TS3M|}0u^XRw#4_mUCa%*xa60`M-^vwte~49~hMS$UJoECh89A32V)=<9zzqSK"
        "iQXHT33C_-(EId{WxNWCag&vlHo!C*9*!cpKDbdNETsMyeKG)nCWgOOy25B2hk#kGm0jG*{cd9c;~JGjisX$G7cA+2$w@GI&LtLPNSU^OVB_z2YYe&T2ry4h"
        "orv0z({kqgK`z(VZCWdK?IgF_-3YyD0VG9^LKa&I`fs~-hCq!ju)(#dQnM>Q9p*8;ah2Rl*pxE=*FrjUs<@WZtiC4oQ0@8*-vlc04Xbl|JptGGc!*PtWYYV3"
        "jJ)$5FhxV{%}nt{tHKM2{V}1QhRoA@p_dm$19cG@uEMhwn;1}H*X8MD5-QGoYKW!|EsgN{AwVF5L`;Ja3t3E2EO~ELW26}(5#+#UTut%t<Foxuvxi=p(qE{b"
        "ex!2|<qh~dU&I23?fSVpKh&L7w8Wc*$;U?;X)B!AE^kyj^`fiJQ}*$uMJudB83kJThuFj034rOnWJ;ld+g!)XD&BgtC@9kh2z@@RxtL0mWS?75k1><n#3rJm"
        ">#KZz2|&TVnO<VoNpnr89ov!e*I#)f^AC9r`$##UGS`s&{=5*)ok1!KVoGCJqN-cvYbFl<yJ<$}XVC@ykc-oXDkiXLsMWhGVmAtE<D+jT2+wx7S33p&8scX="
        "pZr{JQ*-#wP#@2#n58EDGE)=@BzfCTjCI;B6U6@o;jI$JRuP6YY;?^CDGeq&ECCKPIobW9X@jqMz9{J?s081l$2q_X@p*64O+(pMhUY;dy-yS9$=WwtWapNU"
        "cxA>T(i0Kd@n+dycGODbO~jFH(K?@AQ#ne*|JqV7sgmQxr?esAV)4|&_n`g(2(cX{clj84H{d&w2)y=3n8VHJKJ90?1k5!ppJVv09u7)AogwTW4am2^=g}&+"
        "kjNy~#f0{LH)>y_pf4&LdpL9Gc4(CIVL|zxrts;@6cEDz3sm2o;w<dS4<G25sK%A%Y2}kueUdN^I_RVu-Rb$$@f)FbpjiEP(YBr0Z{HJ=P=-2Mdn{V=+S0Z8"
        "Q3H&pNYaWg6_JVXdPnsAcaM;I04pGn<t+TS{2pSb;ttcRF9A`ILNXHq%jFc|FL&7BL)g1F?5JTiOVpN6iq5?F3*SYn@O@o?Y4wmB$n1j6Z>sTwSJJcE8#U9s"
        "L=a#At|q0qh}sgg00H0(f*Sw;e-Oe)vBYQl0ssI200dcD"
    ),
    "src/eval/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/eval/stats.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;1j?J7hM1mXb#OT71|8o?^-jhzU?EbpT!XVi`FxuLW%0&zbo)!L^7?#@!owhj}mt5?RDCm@J%Kr$I5KjM$62-R$#wA"
        "DWkrff@7S1u*U}wx3xlW6qeKa#g~9KkD0jHGjuOCLGlB4(~7XHkh<;yRv?pe5}~|6yqN~i0^auTwLn%Y*WZ*#Y7M^y!gv6Ee(|WxfyW^uDc+4Yu>>wwxX^8$"
        "MZ^;AlcDP82o`-{5%Au?y?eifGWKM~%t1pAk2)vmIP{3(yNCO&^fAy;maTUgK<psc3?J14W|78P#5Pw)08yv`F*dIB26zT7FM;?<^aU-Z|D?Ec4=jFn_x+)g"
        "PsAU6VH^?H_Yr1+3UnQGue1DIZl@)10hS28HUIRzKhIjR)Y%Cy%dEI1+}@WqXw9L`CVkc8?F?P*QcJ=@Mt2N!9IyrAhNsFm(MTDS3@%l9PSn7b+`1cA29LYf"
        "w@lNokwj;y<nAf+?h2={tUG0XXTV4Ht>_ui6}^MjQ_`+8(U#f%vEWJF&*AHWYY?S~9Q-n~<Wz3Nc5B%yxhb0ET{xI4N5XqR0PV$mBSj{Ijs-EZ-?PYlhbaSZ"
        "E@a`^<-wX8@Qp;3v^E`|CshH+(G8r?J>j9{Y6jho3dG{*g^I(5E8FHvVW?(03man$$Glt;h)*;;yQ2|oh3%7Q<KyHTxj^gD$mSQ{|EfGPrWCn980}I#P_kH5"
        "uo!s^HzuJRN3Jco$YZxZwiXWLQN*aX*e6#|4tTxJzT*l9qAf}HAedusPwN6~Are~D19vvSMSB|~@fNS64oeH0KkVnP1yfHB_-YK~RO&joRPBPf=F^<uq#~BN"
        "L}IkA%zTl$6?sKQ{bxAsVO#S@2b|q&H61pRXTAN<8H1r)8Xe~+4L%7Z6eUy(2U-C)v$TjDMQaF!$P|OWL9D~$wxy6ul=Nwt&Q}lFJYPM~1l9X^S3QtbqtQB~"
        "F2k0KZ0wuE$JINR4m`UmL*ze)b&NFM&QwVr<4}c?s9fbqY&Z4&c<Tb1CFy}!p0}K@QBvG|<9N^6-6Ls8@Q9|rlxE_Sc}WD+iU}HwJ!Udpq08)P%7W*AlN_!$"
        "a{ze)rz$=_u9QNXFEyiI5dZK(O^_&37m(dYEk4zaoJ^Vjr82zgx<rR}oyb(4<&AQ#5>y$Tx$37H-v1Fab!{fcfZ$XMk!$fp*X~4Ouky3!_eGMtk}yatUBj|8"
        "t6?k9H>i2;9Ur)ARI~Qew2?c@wK53Gm9A$QNs6@_+F7=Rvn2SPm>aS(sK0$2tc!t8xas(Nk~d)1#GDK-XRDGvq{VL>%;5rvA_(&OlaBN(_l~>`SFIgWSa``-"
        "esf>|IX+fYb15x~@kbP$B93C(xu!5$q2%cKiYixZk&Hd_etAl~N7hG^a`RSwg0n`*qfr@^Hza{tOxbN!v)KvwDFo3$p=o#9{7QqxpgX$(yWlSs*KVQuf0Z_P"
        "@F9dc52jdQJ}sWPZC8i-_p+SkNAz-<prfV<*q!H^k;a$e8FS-dcw7ffF$r)x_&3U+<BR<f<{v}-#cHY?<iTk^=5t4st(=n)h^xDOLC?~PXv-}erj89EyPi7e"
        "zDnp-Goj&iwtysd*&57fz5vxQ?InOV=<R-!J?BbZK;9n0IO)^rM5J&l3&&6I!5_ibEqsbwYUo6Jw;DlE$On@8$_vC?3}DLbaN&s?TCh{*!E+L$aJwO(t;X-F"
        "*+Z5?v<`4#yle{IT>SoRVS(3pt{n7o=^C$R-BqSpSwSP$PM84|F#u2>*Uv~2KGTdx7fJnw6{yjHf{5UBkZ>8#Q}Eksl()i=8JX{#vb<fwXM9{wkEUi?gfoQf"
        "=uPrvkLI{^v0qo<q@_`j9a-GI<2^c#HePLn&NfKH0UWBQzQrcbUf*?cQ#lcRjkQA`EDpCR;<etSRNjs{B#?N5x<$0ixp~Y?lJNho$JUwbI%%-)oCkscZw;f$"
        "HQ0Ab_>FF^t3599w@~`&+Lt_`&!a35UmgGX7v9=BL$xQ_U+hAi#6psBHn(FPni&dI7kp`?@f*VZ?|T_U1D+AqBh0c4fb4{Io>=NDC=8ALa8bYeG=b5ed7+dc"
        "4)w^IoCqff38eK$Ilm=-!$PwGJtsYAcmlV@7oYm?Uuu@oW{0Sk3AN;?Zlw;LN({s~%QPrGX{#3eas(DlM$6FPBq1{UV+;Fjx0Pr}T{a5R=&$RgoY>om#FI2#"
        "2I<o$mKE3xOBZL}Teii?f0uIpKOrHL1ZbEXr#?XCcLDi{Nw)*?+?)yH7z;}WBXZ-1p-b)*yh@4iAzHnAislYAyoiFap-bu3^K~}F@f1F|COok@0_pH~zzYAC"
        "et(2^_}~gs3jv7gTRkCBk9)~H3k6NhB7)adY0Wev`ddNn^;9{%SVSTyel-=Xu*Q+5;PV`fnz7E97W4hp4tcbEClm2Ru+&M__f;h`<YxC9$1b$u!&pRtD3~PH"
        "cR1K;+t+vE$T2n?kYt0T>#~1{&*ICpVJEN(3S84|=O9w!UFyfCN$N)Py3j{f!I59ys?yw|oRr@gU%c?4N;*)NmOvpnBG_q^XK!S;J&X{0hIp2x0m~btHpwcz"
        "kNDp>S?GI}h7w+fQ?tzvzHef+put`5T>0F&0bORe*h|toF*9vhlL!)16cj0faKfG*$|8`5WDwW*kV5L9LFO89vr{l>?E3EYp0CFzpvCj&E*YomtraoMrg`D0"
        "Tg(FDv}(K^ALOL#gl03&4je-|gz@*Wp_-_ADBOWm)<czIwRvi+Su5$Gt90bCHHI=XT1ckIGlneRbCW7<FC~E<;K9DDolbTD?Gj<Mz*n1O$g8I(JK6UAZ{}P?"
        ">=(Hjk>dek&GLkOq}@Yyd80|P5De}}f}d2O=*nMhrP;}>5qN8zrWxAU-#I~ElDZJ!s;wbY_QyOyQn2X6A-I}zs+XB@HC7>?*ok(mt}TYpiJnTco7z>i<^j{<"
        "RGm_QBmnv)escidRz~QF8Hz^G0PI^Kx@kitzg+Seu7vGz7>GATIUCzK?q!-EAZA5x!R-J5i|c5HJa9`500FZS!6yI!;;7iRvBYQl0ssI200dcD"
    ),
    "src/fed/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/fed/algos.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0l!lom~JCXb~JMw5hn%kR~bf9<0PQHJuE<uT4R%ebM7Ae(<LIeVDlOzZ<8xh#c7hO|y<MhOT-&5`6#MLwHX==N3EF"
        "^MYZ~4q=~9<Wtb<aL%FBi(uhr8=oN$Hq<x_LJHw^NHHnV;#|UJ7+JDmy;A?5dB>=hfkK3=Xo8HZ84vO`Ck91ULiu}-iUw*T5!L=aiw~#!Ps>3!)F5r8THDtM"
        "UZO*TM2T*z6sE3!1XqE#CLz<F6UwNo4@_GN<o>iY8gTQ-)J}eF(_{h_>l@Ra^I=nKf)Q|(fLS>8TLQS+v$9X!eV=`=v}TM$Mm4-Vw^yK_-&KK}vX$JdsZ>Yg"
        "Tc_3%eAeiFG;KJPEugSc?*Qy4iMYrQ&8Q8%c9!-Y?`vb7vA05xC}&O<ueK${cP=c>zO@cfQS=eXBHw${g(N&rHqtR&QTFNUow$Z9tl$N;&CWej85i*k(XkF|"
        "D)o{oPIb0NNZDI66Y4+YuXlAImZ|90C$6}*AL6*Yl@wtvM>3MRa{*J|-7aGRqkZoccLtWDtFt%rJ70EWN9EJkU=I(9h*g5GWq_n0`>n1R?(}DGV?+d{$sZ2>"
        "KZ8|K?Z}XZd%e~nNa<;x=jPreYMJxw^$YvjcKn4%k>=bYLiKSV7eppOB&J5P^$AGl+Qw;v$H!J2Za!OD<l%GeEV@6ICCyRlAbEl|XI)y9{KqUg2i{UJX7uU("
        "0LKuSnV<=4s5QUOh4v-KO*cLTmyVt(vPcHzZT=rsw}!e*yw3^Bz?)~dqYAhu=jNJV@^L5U2ZFh4uaU|CLZ67ngihnq$|t*BXK0tyHh1_Ur{{dW92HS7GbA)9"
        "C;cN!NtN~3c0bJeh%W(DkPXKBgn|}+?bX|}KT~lIY5nT=8$(>nI>HH{^RdWtrJ-LCWV7b;HDtioIDDsZ4z{U#E0!t0vSy3joAdZ~vJvL;UDhl(>1#(p4E4--"
        "aFe6dep>+~DqLtn%)%3hf+ME{Sw;_1Xv~G(i{i@MKrAOsb=9JVO=HJmnfJm%YSxDSvy2kA)4`)lWROyhGerN%Q=OUaX^+Q+KlP@l{<q+DonGYAvQ%Jxd-GhJ"
        "@Eot+5KAL+Kdz>h9_-QI6KcqQts&hm;FyEy!{X8_Sd4?~T<%GS1QFxQAKU2V=I^Bf+W*b|XHZI-%?Sh!BZ!T!r9<xo&Z3uYXeCFzT&}ChR85RJ%g`$<eWm@e"
        "KH_n&FhNBtMTOUG1G?`U<m~PI=sQEA2=&kk2K@$}tD5w<5!@mo8lF@`38JN)GBO<_<4ZN+Wp`LDe4uB7{=BFXUx=<8S%W@?q5DAkQsrKMIcw4+RYRA<H9=~Z"
        "?7p^c^FbpBtPc4&%&bS2NTY`!;CY$I(uJ6Ce2iZ5UTU&zN{DHeUZzHad5H$|qE@A@rLkkHTl^}a`k4>%@phTCGrtvzM_CpSkwppBE5V-0cNJGByMpPcYk|O3"
        "F(e84<_I$vm{`MRqZ>{vOlg`9M2w!C-_Uc@w!aa;ZpR5t!h7dlR$(E}(Z#&O66N(}8RU(NaMkbt00000{;UV8Hb{;200FrPmK6X1@+(GhvBYQl0ssI200dcD"
    ),
    "src/fed/sim.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;2(kvMqL0AXb)IxK>@<hrwk8Lsp!hqixE|Dw&wkC5>f|05cS}~Xvo`!I)Kd8sjED2`ZP8*ZtdE0g)SSYlg`T`nWiPn"
        "8*}C|>@A}CZ#C>KoHF-rx<#ta{@gXKK$_}}&;Q4uxTx<BasS<IQ7EtfCkRTtY~^|1CO1_HL&wCp3`n`o33P;Xe{69FF)x!sQ@~Ba7t6$8IuBOh*!iW6v))4O"
        "#tAcWTP9e7-%~Xt-u8M#nW@I-^i;0q#WNFDUDjvMIDXu_)Xza+ar6`1m-A;xwBPNqf*A{xef)GdXVY~c(#;QtZ<g=x5wQWwFS!ebrs}w{K;t%D6H@zLAWH3~"
        "dreRaXhk|LI@D+}n<q~VN7Ho4IL0XZXYFkkz?TEaB9O^#=4iVgmyM(<uP_B4gjxM+FN;x&d1K$?VbfT6F?gig9#1ba#K94r!ok_{P$ZKMKLJfR7NIU@-=#Fd"
        "q_UWm+UN@ZWBoT69^KidsvZ%&nfop?z~g`r2oe)6j2eKQ-M$-nNptuG@oGisW>0|;%hU*K0Wi=cGU&MYbVY;hOJ%DG@>)tmW3`Dx-x_{R{ueG<ujW~$)N39U"
        "zw7tCPuIQ=^oVmd=6ds@4SIS2_%<N#P!-KS)gu_Qj@He)A*<chOl+@un_(uFk>A~}9E1X4hhrajZXlR?*ZbpM?8CgsW=1SYFd@+l8i)ABj(;1Y)<@%#x9%RN"
        "BqDVM#f-v4%-%-Dxik(W1g*G;*i6_Q+q+>nS0_n6vS=`Ii~WKVB|D$S5iC#LD})b)zp!?ZCdT3A7B2KpLPk0+jHWE23++}fNCLBS7s;Ygxl4t8c0(WrEGH+7"
        "w6672O{(@{?03DM>LQvNUfcUg%-7rn3;X_GeQC7D#vnrc*dPd!Ew-GwtRG#EXy!=-;JNQpa+qB|<i+3L=#=CO?uDvp;9R$v4K>L`1LPdJO9^i?gOiSNgUM_X"
        "2Y^|MeATB<(4W=@*nBko3TEnQp+wqYl$Uq+#OfbaPsHIT4j#J4cmmN+!O_QCtzRDP+M8vM41fyR-obi<$l4%xy2-s^Hf8y>$*HB*2G@>qD=5Zh!=7i<G*DF+"
        "YZ7#M2PK>}P0CQlPG~}5k<^6~P=Cz28XjO)1i8P$7{FWCfA`aYjf(sqIhQx`1Uqjk5)!lIVSeX39FXs6FWkwf1csSqoHSmh_)_JzY>K%J(#R-7Z$C2IPJh>="
        "azw&5_<ivXY$60FaLh)Tw#^{l*I7DRW@RX`eextOuc-nN5vS+IH>%(=6>gM$-WjkX4ZbBGB7(mN>sG@eoD>fanWcMt;f(M^cEaapK4mrdLs3hH$W>xn5`&M^"
        "?WBo#YXlSvs3dCg(U_E0!nO?Fa5?)}z|4qVH){2Li@x}zg~(xqOJBM$wASN7M7iQ7y<smi9;L*U4U|C-&X@6*j;?4Ew9NPtb-Gl<>$4mU)nn=qSCwfTKiWaV"
        "E5DY^3cFT1#lvTvzvuzA3k>p(F7%O-j5AXwPXuy&xXbeD2s#jg*YWQEfQr8N?HF~>sG+cz{c8SRIjgNEsJ^H)m4MKb6Ru*8O62#E24|G~<|GI>0FLoFi`YKg"
        "dngi73eJcmhYLgEE*lMAt;@mNJgH<QbDPiccie$KAfZasJw3Fd6qgO&>OZm=TIYd&4Eh^f-_6nu-R6KjYIdDIF8l1*#;dd>gHGW0np?xOWIK!8Rv8r$s(d@k"
        "Ij}9MOkncZ`?Z*n&BXA_QkbQJQj(SX{qAVlbRi90fb~+b1<$EBqA&Pzrac8<Vj2|h-0NA#<|@MN(3Q44y_&<KmkV3kKK$UUuSD;O+x{)T_b+kL0yuJRvq}@h"
        ")dQxztP5b?@D$}I=$cYZ6{2jCCffN~sqFv;A`VeQh!;MHKtqiXOyZ1D+yFYS@{b~{om~gn<{{zR4QH;l{6<=*_awqXV8(HvzAoI>tKKs~dhO`X38-t<bx-zA"
        "y*?D=gt446IupH8O)=oDIJ8TEqqMZlrlojt_~Cqn9uj}%XM@Ykjxb2rCO$@}pbyledgHPE>0M_;J#m}-uP%RmI`5qhB!M<9BHKh1I0iF7yj4@T2Hn~#E>Z;P"
        "Sz#>cc5t@dHy|DqdJCtuUv3$AWSc(RMBI@=Xd|)l2H;wq5=SPdN`r)p)xa;gT7-!{FxlkN=0HetJpb+~n5VfwY#RzR;&H+Adb5#?sC~bc|F^w5`j9Pfg_E^b"
        "%dj}aDsB5?)4FU+orUU5?BiDaRVUuxdM%nCX^H7U^+{xbG6pEV&hb2mPi3y7d6I;Dh~hA;sx<5o^`48JzQ6s*&-E88+JDoAK+rv8;HT7%fhHf?lehfcxS#YU"
        "c2xaaNRlM{2=Ypr(JFFzg4ZG{_5w8rU7%*sluU_V9C*_nxwPC7GQpY1GakoHlq^$qu9ExmP`jonTG5N=!u1&i?ZU?$2;H1FT^!;Cx77bMH;i(iZ$;EWBOVh*"
        "H`~@y*O^2sp>oCp5HOCv=M>;y%+=dPpo2gS88N3b%G<KZw?r2!$A+XZ>?>QEcRHRk`>oj<gX--BN|L^~DCiVj$7B*sy)J)N-JR`F?|1~2|3q@&4<`U!<Npp>"
        "7WwwX_65p;iFg{wefui22}`PVTQ|xN^z!<@fvkTEIvb>|U1V6)FH8<gA=-occlj}G(dBv|Uz#`P7hZMR+f`GPrT|s=qcjL*R2bktT@%smFbx=<+_#7Hu~G3^"
        "tg_f2zFNJA>n88TJhES$vFM9|XIV>5o=g$Cn~;4J$$3=XTon4xGs!=&JhtNv2XX!B`(rW~Q#vdXivRNoA;^-;52S{K;=61gMZ$#1b0e9F*MhKe1n!=v;2blz"
        "rBG*GlhnxYnL7|c)uddBs!#JaS;m?s4&MW!)5%QB$qTb$yxjblRr9ow8S~Y8#>^HA+ubxK6EN1>vVRdeM1AWc=+}LM(>pDvXbXim`QlY<Kxm>%;6v%a5;lkC"
        "#Yp~;Ff6--?EGa**l(%q<Mh|5wTevMCn=7r@WL)ok+es_{Vp8K&SkTbm81Bt3ke&G*D-S+GYeXSET?1flEsc!z^W{>OhyAQC%_9Zu<KK}jeojFi<V8Y?QzPe"
        "rN}k%-<|Gtm7Myr9pe~Fz_?afQ`jN~-q7hi_`{z&(O5Zq&1a<wD2zm(Z+QadKy`S<6onyt?xVMMj_n!o^4o4EvILoi=gVCpBwH=6Uv`4eBIGj_ZxlcIyp@=w"
        "-@o`cZ7o|vR+BHfn+P@eZc4^wO=aWz3>0yUDVV+MnT9w46J(7lcOo_4QR-R?x2pRhy1A2+E_A46b48~-^WTzar7Q&+pVoTyL8<Pq8hfLBD^`2#0osu}0U0}*"
        "`^^y|N(-wTa>3WhwXLJstz(;FgVmz7TyWhgZ(>`e13{PFoYvG3OeZbNWz`x=)LRP-eYb%x6}leY#>0u3yeGD~z5*@oJGp@%7`zM7z<s38)fsm?BJNqN+P|)F"
        "0j?UUJFuNvIQbV`lwxOjSp!Toh)k^n^$%89iDrI5B$fJ&^NTG~SBu5?pF=Hw!?Pq?`-pk)zHK-!!mt~xcO$aXdTPJ;Ka3(n0VzKQ!(eGl_mLRGAV770>wuOY"
        "S3GM8UHOPbCVd|ApPWKG*12F$n1GQse%cAJhUe`hja-sWvtEQVf3zo*PH-S#EzMab^#_5r&>faV{e;U1ffT|<m>h$b4q9manG>b)z4Jh6(MSm`sv(8EXKIy|"
        "tc=N-fSxFBvi@;&tg!l(Fb5b$pw9|&1oQ75lP=<bUsOwnJJYYDSM?q#E69Re%&+mhc0w5CjH8&^*2(u{KwJ4ypFrTc1~~@v{>b+Q?Y|E~FimbC?xdGiC5<DV"
        "D8;y}d|6or)%jmlFtnfA=^LPD=BC>>I2b5R?KxD8Qj7_21Q_lIXF^or(aet_!9K*TEWE^OM~IM?QcmX~`NxpEKtR*My1!j)3;!zXeTnRKF6UfCg2kH(61bq<"
        "UW;I;c^N!7#uGXpoRmY@hd&=og#(KudaF@DX!q;4N+0sX>5W(OXun}s!?-Do-gS(4mZOr$T(oe_42>ccuOP~l`zCy{di}^kR*wZ3_W?$bd{8eyHI6LFQK8Dd"
        "*t(Im{r~^~X)3vgvmL2K00H6{gFgTOZwZnZvBYQl0ssI200dcD"
    ),
    "src/fed/train.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0yZ&nq2@9Xbujp71EU3=QSImrP=E>^GQQh3e0YKShCoBlyhb}FTnp3j^DbeUJvGp@cG{m%AOKnt<`@dCq@#cvE~~C"
        "RP(U1a#=M?A?CN*`ZSw;P+E-)TqVFPOSkU$d?8KV8uB{6m5^9GiU1+x9d9J&YHa4ZB0MLnuz9_c`tSq8fmZm20Ol<FFYOT9+ScMv2~LDXw1{&eJhhhz5GQbu"
        "xsg`m{b)~+8)uzM8e<-;hr1HvEXEh*u<N%OI7f#m9f4BL;X@Q#hC^V0J5gY8#o`l%DXYhw5w~IEhGe2pHd8d*bCXwXUK+9`uUFWy!BziM5>b%d?~guF)dRH`"
        "zI;N;YQTH9C!}B5cV{dNC+jkCq3G!xF<|#K6CM0)pKxT`G8?;mE88|zE0k>_pyp&C4wObAZPF9mPdJ6Ko##D#2&BIkO=rtizAXO!ZaO}WANz>F>b%o(Z@OWw"
        "p)R~+TD$EF7;wxXRX~mJ7<)_nFm}>vZX&Ny@e>Z169+n4J9`iXl~MBJD>??+g9Hj-`JhDUdDW(nDut9lH5!0L@JH0u-~9K}j&|=u53+N2Qw52YE_>@yE{^x2"
        "vW=w|VBRaY$aQ{X^5KnB6YA;}4s1Ve2Yx1)>aD3b;!y?!8!Z%0OZ>uK?&n!ghy|_tDcy6Iq8VXd|98JguD_8KgEDC9(D}h;s16>=F(Ocr;6=2o7p8to(53>m"
        "<HyKQNeD;=-bnpe2e(>FZ}p|Vl)?jum(4Z;co%Y3XSM`%AzB8WTDFcQbO3x~+)llKRaPxqr>6SGbG{vod!Z2J6d(g@yK8fVojrw!XK`w@;@Z3H^+|_g4JgzM"
        "&5xq2Jc=7Few@ujt4WC5t{5a0CJJ>-N|ZDWY=ZtKGA$|CJYp0Sz9|V75xpmVs6&dZ>GR_6!)k>uh{N)r@x##j0ujH4xJ$IoVhU3l<;ta7KVj8BAu$x?V(61B"
        "l7d#5edxP8NFXDF@~#Ev#@NXRe*+3N8}9JNX1mQj?A23zC#FVy8u2(x^>MW#<n@KDYNp39;)duYl+4`gCnT1ZM_r!N0rgXqR~sRv^-7(cPsh{AHKQ%}lqTbp"
        "LK-|s(GcP#7LkBz!3^gwoW)8H|Fc(n@_=<)nl3%u>=X^x$m}D(B^(_k!%!-ggWGbTN21xPK50+T(Yg~+aQZ9?41%D|D9C8<Qz^kpa&eX3kEF=e1q25+`XgUn"
        "ce-2?wS+B)D8|znoDCpc>%DTBen3bpRa`t_m_xhM;_2balsP2G4j!~We3$h1F}|dH<|ekt#wG#eUyYX>y18T0G^6{T&(MHG*Y!C$=4GFP1Q4gsL^2A4*2gGS"
        "iVWP9w17KYS{iu<X2W-H+zu44faqv0_{E!JCbF5O&zHanBoW5u$E!k>xhgD~lQ~0io{B*t+%>2h$Xtje(a7B@P)*h4w@;8?o9i|B0h;!N7LXr#G%NEnK8x4_"
        "paOAL*|Znt>*fm92pB<Du0}o^*8Eb9HTWs-aW|7fvZah{?7is6y*-B4lHHP|eX>1dsFqg0J;c0U<a0(RJ#mQR&jl}$q@ws4dm#dS>Nz3U&x1+HBbSeS4S{>l"
        "EPo1B8(Vpq4I)ma0D^e<7kzKoIR_bCmgGN+IE<obC;(ihr)nzFA6JuVaV?V94wVF`qRCF6{$$ya5(yW7MuH{ZBbE_7A7U2*R3)%ZMr$>!rXu?!<MtB$n};y7"
        "uLnaJgt$c^dyJP3AmFz);`h%)YY*vtZ-=+z#E+1sO7+<Jt6GiH5qa|Bw)VAn(+d=179%N2kXhfag5h;24wST_r2#X|F3X-l-z<9l@SyqYSWR-wxv_9Or=MQ8"
        "TvQM*LK?kkR`AD9r^Abz7}IpWYKjt&fB*mhxd6vujOuhJ00FiO{1*TKP6^MgvBYQl0ssI200dcD"
    ),
    "src/manifest.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;0$C1wOs%aXb_C21Enewm;{KRucI_8X<1rPUK7Gr4pn+!$o+{q>m$=Ws=VDI8$JsJ{E1MxsfkMBuIfOQW9N=KLrLj;"
        "{+`nOKM3WCzC0u2+^bAnO46Hzy5hI#Z|8G^Sd@(3{d@odo*g)x>e9^dcV=rS!!Cx~Ryx0CSX`WThDj@gSa+ZsI3*fsp$tB5?1UREu;@puPTzNC!PEo;YxUid"
        "-R0>bk*`WOk?~yDJ2Gaov+O4!a(2NvK-a%}UVI68Bk>kL;Ktm;ttRXl%znu2VSESzjX#EEY|}1r586a1U!{H*+`Vu46TD)XnNoC#E$IS~INR2xy$}<SSF3cN"
        "PJ%U>kTs_rTI5Wid@Z=)d}P?dUt=k&`&h+zpmy#xJ$|T?`5^1{u=af_x4T)KcUIVtCIFan#T$;Tpk|=+r&im!VD4H^NaL^uRyV_<L{^f2gT$HP&I|v`wqqH|"
        "*9eMzhy0!q<TZGyK1jSNi{cfRKf5Bmk#S{m=+gqux%bUt&RR{D)|U*2KYFd1yOAF%wOpjFokpz{;MFbnguQ@_PqcPCuv$W}Zijwhy=pymVS)j{8r3Hz;7l(p"
        "3b55HsU2}l180gJsl6ilYSSW|5Zzw&2d9yVs9UVY{YkJdfKF90e|%ZXxN#g+?i8rc@K@`o9Zp6ghnO9TSB`O;n36m3;U@=Br}Te|d14crQrcD~>*q2{=NRDn"
        "UaP&>kc}HJFGAExpdo~Cb4C4a$C(cYfJ#$S7nz}7Jkg%tFLkK%bHsQZ+c}?uo?faqxpvN0)$n-zGRa-lg<4<AsQvixIjKb^N4!39FwRcrU&r?pW=s5afG}Mu"
        "exaK4llv{&2CceX1Rn>a9II}9U@#!eXK<PwuZ<F<*Kb-;&Y6gs+hR9yerP6Mt6&QyhJPHvgfP)Dn26XUbRu~=Tr*_Bg+{4(Zr!n@YFhCUTGrV^f%gLgD~>>3"
        ">A0JxawXeuI1gU~kJ_CL9ZH`v!jtF+IXNg`@QuY`<JsDzX)oD3CJ!V@`3YenY8SFl899o{b&bAz``rAlWVVA)uZOiNBBjwYd4e`bvLiK!HUpP3-qQEh&?!Hd"
        "UVASD9iWm;apF9t-zp&O>NyG5Z6_+Gy#ltMrlRdn$ok9x%wfVVj?rERX9SWmbOxsxU;hR_ur2Rp3Yqmhk#*`}9C-!LYJowF|Ghw8lmI3;_~7V(sO^ZKts5t8"
        "6B66a96$o^L<D~Y=6i-7Z#WtPd)ThaS(l3I<zb|%=og8$u~~5}Z+JDAf1JQpIueG5NKri^YVAGH6<MI`s;<VSbsKznPIbeJ<(jit<Qg7BX^2xj%Gd7OlG5N#"
        ">rKZQu}oP+P+AmGH?Z9Ak7Ru12rTeh1@-NU|H!pLHl?W}YevS&8MS&ZVx(o`Bz?)iZ<47ge5u&P^I!^Hjx84`+b?yV`$J?R%D3T0fsy7;Mo$2SQT_uYTkaS8"
        ";Fojlquv+rSQPSTL-<jv1P5qy@a$;+ok>AS72@j(+n?hTvF_=HH0c)pdu_)iA(~ko9rekHYCZmD)oh)rJ2Qne9=yo}2dT7*Db!8EnHuvU7Mre1CryrfQWG?9"
        "2ZHDoTrcO2$TNu1eCfZtU|Sv1e#ibK8e8943U$0<%nxe#<-T__HE#lpt%$0EJK8R)p~%#%K27-c%Z|;l0w6y1Ii+KHLO}=1DRCP?+as7p?cx}4DD0gr^<R_~"
        "zS8b3yw$LDIDarP4tvPxM;olG&n7*3()C(PG{EP&d+Zm$F3S`tcNN@_?jzJok>LWt<OdVbkXb0_iYY)_!3@`Sk1U4<uW+WXt2U;yn3IbE(#GC0&9$ao@BM2+"
        "Gpp<R%a6%-UrS9)Rx_uV1~S0MtPI)A=W)`V=f+XSP+N~u<S)1h5v68SGQc7|!7>`800000=ux60LzMh}00Gep<rn|}glTi0vBYQl0ssI200dcD"
    ),
    "src/models/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/models/budget.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5-~>PdI$Zz}Xb#N|720g)A1{UJ5Hy`bp&y7rtTNpH!PJ%T?dXHH1j*Q{C2;I%otl<(gHbHRQyma?1`_3=N#DfB+nNxH"
        "_N?2|#;;cGpR)IEOq-exxv9z?)>BCx2a!}=#OecyKbX-zp25iXuFNmj+mK=8L4)nVm4K4W^-%A<q3-*@>j}mSWd|Z*Y7q2E{9PCVUIHHDpr0im5I^0z{5QoY"
        "yC`r1fk6O&fzyl4Ng0cREZ)SMt~q84)hbKlktY^?(xy@q;^hRsMC2p6d6GT|6B}Qd5ZG@lo-A|oV~$hI=q~GX`HEWYNL4{_Y35*wBC*>gf)`E1?C1-_M@bp1"
        "14JXpSqpoRr}+@$ZuhZjR+w(bPvAj#L8jqDX!17Ed`f+xf`m?<T^x>P5;G8^m|$54ho&;^f80m){ci^pHXo>?9A&(WTs}oCWKK%rWh6Kbs89`eBOUX;2FUTV"
        "QJSe<75ex9zq=h!da=k8a~RS{<rjA(VYeE={8>)tv#snUId;Zb);0)jY=)HWSrYbn{Mz^^_;zzLf-&KB?RgPGE-(pvgDDTTI|lIo+AZ1k(o9?7cKwm6JQf$!"
        "#4JJhL1^fv{n&{I{8F)esOn?d7@F9uB&v-)S`6}+OZ#){bphE<-T_Bxt@P<w#jTmpUv0bDcb$7oYW&^IR0F>8ZktC)ry~;bD<KKv-@6sBh+Af5fl{+*X^4u3"
        "Hb=P?WSo8KCq9*JYF$s-VQ>-GRHOSL^Z)<=5Qlq%Kyce+00Gtn!3Y2V^i@zYvBYQl0ssI200dcD"
    ),
    "src/models/heads.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;2+QnbX@=uXbv1Jv}l0XZSazZu&paK0?vbT2S)ataIZ|G2PjBT(bvGIw90w<QeAw;^4QWuR-D_ZZWv-U-ghgJX6I2G"
        "H|wi0sn+ZM0}e)qRIgnON4<zQ=hM^wkzHGA4~$fm9QQXZ=`ZPD*nzQHpLCcP#Z2~G&-~e?z6*jjnS`Ipwd3bi=yP2P|J7|$)}<R4Wvm2PnMu38M4s5O>@bE3"
        "=G`4Vcf@VK4kucnyZR$(1|D*oI*ZHmIHwg*#MRlnmqoFUaGMzxJ7|DJ4lHCidq!7v?)OOS|4p6lLsMhZS44zEt|Zc4;~w?M=X}8q?`XmDQbctT)2Oxx_ju;H"
        "ohL2ut<&+ILp%%7=|5sP!!7uyLV-}b*QLwREwK%wD*?9~75Z#BPWq4<FuBaCO?^mv5StH@dJ3tGA0cyXzU;s;y+eVl_RP|3Xz#|v5uMB7d$kQwmp!;KXFw`p"
        "4oh$fG_$xv8_!97#xTX;@QT#9G>!@gp4KG#3TaQc_~VJ;H)D?)X@A1`I{EWL8ZPoq5>Gw}^xURP1SP<dfNBUL8)WXtu7&}W!)|ld75brPFV(pX!Q2Ebp+;@<"
        "ZNvvScxb~Om>b)$Eqgc2{8K%F-fIPK{F82%V==wg_Qf0%&jiq8M^DYI$S#-<$w3%w<*=fKA7fjL>@c}`)DDBK(S0gV%w5@-ODkoFvG|-_2k)MjyVS@n_z|?J"
        "uD*N_g{v(Wgd!hO5|G7QWoLO2<);hK&pe(Zr!sg`#n_{^m8l_S?WfI`I7q%Lg0DQ7-5qxDmjSSF71AhyYwrF%`HL)&V{<5{xbuwmF4bGFI$cnDQl4!8;>g$U"
        "vsiE`DTJ5O-8f_=OPUEsC_=X^Gyd)?(4#j7Rd5)$2(;~i$Z*5<FexMgMN?kczIlcauylHDeK<`h!T^D_C3P*{6OL2On}yDTk-Wks;e`-_5`4KNhlP)rNTbjU"
        "WGAjre)Ver?G&kLj1H36o}s#BD*7Tf-^ocPgE?&!r1cG2NL6yAsS&$$SPcb(YKj$w8WenBj{{(#H@uu^u=wBS#DcixB(&>CUe;J?T<an)fr(a;ySQn&Hy7zF"
        "X@FwYbnc8BZA7U66`%y6!73tJivH6a9!U1jugNbR-C10&;BUrQF??YNUP93qbIJ!S_ZrZYEw9dFF7|z3YO?n8qaVQ;-t#0%^hh4*gNytyw%yn>uiIBcB{UM-"
        "vA6t25AsUbQm}Hp(7w8`GY;1Y!DAOnk+H0-P0O|DIbQaTbE0`LT=e2Mz`K}JH=?hwG6K$=<?Xu7fTjtqZhe2Y#j7$J+@Y^g2{>%4SR~e5#>7mP(C`KL@X#eR"
        "<Z$@Z9zzN<Gt|(!ypvasaPMAUAD^+aGLEf!6MZP(bo<qJA>hOEv*9auCL`LJOxluEl0Z`az<;K*1rJd#7o4%8>N46>4|Fg`qmw4??(4f1rtbuaN4cQPl*R_9"
        "bX+V5@l#-k%S#4MiV8P^KZl#Y#9N+xx(18VOhxWUw<21{8!M#^(M<Bn1q|ve#Dv`BXp@%PX9G#MHpy=<nc|-~Y?CqsybGlwf%v`dK9d&9A5pS&M*Lgz?Un(-"
        "$Y$=nxu}z>xV()V=1x&2*++0j=_G7vBZWn8=j+dXg5@)kKzYV#q4cw{6L6vdT3((H87<XBj%VSyX)U2cc2fqT12Wr{H(X~Y7C#=9+#$HqY%-5H_uVR>3Z9A`"
        "d}8Ma>*gvn9x7^~iEJm=N)wS=Wz+gv!vaID+GXm}%X4{Mcn$NA6;v@T7O+eZBgQ(=;-B(W&uLa<`oS%sHAKSLHaub<lUxYmE;S4ajiQasq@C8Yi~OWw4b^Yn"
        "G_CdYp>Vu!vh<TrY2c>!t74u{gr@ZrcozBNx`0x`z{esiI#6O=kq+S#z!WJ)c&(;I&*_P{xkWWPXN+R4$W(eiXKDQ!w$h-Xe|H@vh}{+DDcb5Y3Mz&SEpMUk"
        "v2z7XJwwAt>%J-LAwp~b@cy;TIe$gqatlOZsdRBx-l4;hx2D7;M78`~mlr;I@ObJ7;683h<U}d+?>SL${i`&{Yz6Hu@2J1G$8&x|pjcLvk}hT2z=E--mhStr"
        "MrNzQDny*e#i=pt+G%gFczPFYUQyhrkN7<A9jddj4MW3$c0ym>m2KBS5{f@!=0+3O@R564CnBH((CwPcunX%!?X<-_F@AC=)BT^7?yy6nE8{ioDOp5~bX3<S"
        "Jhh_?iey6qba-Oikd!cC(v3ZCH<5`=Xk<c`WbntaK<p3Ve7FF+ph-dpujHEH_OFrfw-IRCVleBjkLq$>IULTtPjD$?e7@(-Wbz(4Cm_{hhK|13?{G4Z0`kGe"
        "2dCb~b>84l-;Zt#o_r%M{J{XuYyc7R4FaTFY)ts|H3I{R<!9A`&Lb;aQ-lqE^GOiZzIP8;^PLC;eh;6TlK0%L5iY1~(qDjc?vQp(7QMM!WnlI7Y!0DlKty02"
        "TLaXE1g$HWG_rZ)u|<fGgo)^smM3FwL^C|W+QV^}WTZz1q+?q_*J72PANXK(7%u5S-hl4k!$>u3TGfPuxe|Marbhx2e^HqK9DmS0<Z^x_9m>aeV+7tEOEOpP"
        "W76-38LD+LV&``Sr&>#X_g{5Cp<t*7-#^zV?Y5tyy*CsZL!#9toW(&P7I9jxF?Gw1y`Z?|A#_OuEPtMstXeK0k*)+pYC;frb>q{;OQjVPHt>4bfKe_-)$4;A"
        "*uCbSPZK9KJMO6rE!0Gd9gJ|robOPda%W35EvmblJ4LI3Ragj``(ROK1YlOa7FiTMd`+;SpVfiQE@|OFC1J4#XV(y~&F5^02*X^DP@E7qSiRCPa>FjPqD3;W"
        "NG;SDWZYdwp&{Gidgp_YNdc~EzO2?Bk!UKl&f5~PM${_}{@{P1hUie7^OYbz*E=hQYY<VY&QEl|6=nH9(!RQTy`UYXTL$4yMWUuI{F!@x$b4m35D}l8u2@Cc"
        "*(4j*cZ<OgKs~EyJfGQ~rjP(Db??H`a^Ji>?zvvQt6|Xy%BKqlZ)-ySS{~`-(FWYzTE7`&QX?8!^IuV12c$+|nZYqlNmq^#6tAmw7DVgz{_?Jc9&Ky)nk@}|"
        "{HmGyYy)kD1Kk;H6mxUylcKxV@D+ZR0yl}psv1dKjyR)IW?ifw{EIQYoy6b*ZM!ub)_C<Rhbll8{5TyPMlV}BG?PkX-({7Su*i)X0X~xb=x481_6nv17&#-g"
        "yGfAW0c9yu6g;wIPn^(a#-55wh-V<Z12rSvXl9YeQVu%*GWo+5QN8+IF5i&4*}CE_B2A*fRO(JIgN(muWVk2M;NicPmQoK8d5U^IU)=sa7`w2&1p$tWvp=Ek"
        "Vpg@L6QTb$PkXLZ)V<BxImEE<73VzzOM}Fs=13AIExBi<eE}@Pm%$%|R?}j#VNqu_AI~Y}0Fi&1Jf@zDK+<aZnWcMZ@<#}^97YmUSce}xN<@tg+#$<F2Z#(g"
        "AvmLyjx*Ice-smiF1i8JUysmo7N4IP!{N8gd`HuUBr;EebHW2FeSnGu{kE(}u9y5C6=je?20+u{=dyoJraOtF9rcx^K20B=v9JQKYbEW0)vu8qjOICb%YauR"
        "DXPsytZNP^y<GpNMmL}RSJ)?Lamm)+j4Yr9pw*Tv%#u=nmexfQ7|#G{x_bIY18^Ch<xCuemTGkuj%$j?>`|Ci_6o|W5w<0mR2ycfKRQ?pjX-*^CB<d>yx34}"
        "3kimL<oWG`S<u20r2eY_w-$i)E-(RIzEWEA6-wFI57rVu4<i8tV0oqnyV~WFw*VBp)d}UQ^)lF>-;wb~+N;q#>jz8QC!H56uLK6`Dt%M{hrHDzGhBRe00EE}"
        "(LVqHUG*%zvBYQl0ssI200dcD"
    ),
    "src/orbit/__init__.py": (
        "{Wp48S^xk9=GL@E000009N$DCAGY&-0RR9100dcD"
    ),
    "src/orbit/linkbudget.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5-~`J97hM1mXbldg<3%M&T>Zbb6sObal%uJ=x`n!>2b3Zj#p6}5x#@El2r?PZ6W6iZ4ASCD;ZMq783Q1b@IH`2x$Nth"
        "n4AM<_6JjwX`%x;t5)sbW;o3MuR@MK>F&g*5Qe+?4(^OkHEbp4u2keA3}vhPse9tf*{4DniUz)$%!;mDNb!AR=!iJE1DX&zb(#zRhmNo|#%Vz|dXxDTWh>Pp"
        "C%@AEjRt)A2stW5c%)@(kUj+Y3ZS`GYeobcf}0!7(3j}&Nu-!k;1d|&p2}>n(Aplrm2)oC;6KkQ`Dt>TwMNFm(wSo<7M4S7>C0nz&tZMV6p~_M6lm1l0zgz9"
        "!~c+G^+A75;m6)Ub|6T%{afXQZYA_hMTEL{oul9mA&nlh9J-+oWwllC8+=No^I5@fcTWS)Z87@*^O%mH_Pj)lQwyB*u~ZsfFx@4aP3OiG8a^Y|P!-~ww4z51"
        "8}naDOvS&%X=T!7W??<}zrLX)GE^q1YWy{7SPD@?ZtaGgqmSw{VWIfygPkrsw4Bk4OfJy6*$F+E`(vvg@ZG#qm$j(Cen0Sb1Zdn+-LFVD>5l15YQC2zg&ec="
        "5xFw#`U_K%8};3D*KvXqS3shACrBf+mcd8@3^#Q3O3G-^+gvCsf)`9u+rppcz7(Ezg}L4CUt_DsU@(*_Ok>`Jp6E!tE><f|2MYa82~-DjK*U!_%%nv*Rx+H&"
        "D;3*-Ak*zS;Soe3)oX0OWUEp%ULnyNPnc`K^U2j}KgHfY`YiC|$-FGu6%47_z@;&zOH3=gg*h4m$ywNKm?rE84$GC13yjkzTsXNc%YpxOKs96}^4Eo+u35Ea"
        "a(PEsyz-+PYXKZX#B~G)Sgcrds2JX>J@Uv%yCBQ-d}S}m!?xdSOoD)=;I|uhhRv8d3dFlN5i@YctmUp)<E--MDFl(^*q^_}Zm+|^MOh#)M~QMr6OJ1Vm!);>"
        "ANrs$`y4q(GLa4|P8o3T&dx2;Z*Ys%Q@ThqxMfB)C~%o=<qyC2rD2UK&N3c#^l}`~p=JO8ErLas!d4Qh00FZG%n1Mhmns3{vBYQl0ssI200dcD"
    ),
    "src/orbit/tle.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;12x<EnNT+Xb+q#r3tb?LTeQ-m6MN9P@$KB!M>s<Ewx#LZ-ZOR)I<UozvDy`c(k#zMBkwt?W@$0Z1M~w^OlkS>YUEt"
        "Cu9|j!M_Y9LfnU~pc)ga;@|!)U2qEScffG_$GV>3v@^pP&t0-Gud5*Qo@#?9jN=|k)_b*)t&RK0KbbfvG2_&hs)J4u9WIYz7J{sk%GEOJUiJDO5_85V-e<xH"
        "*46SP$$Qp#l%4x2KJ5VcKR`Q=g^$;e!-kGMt6d)@%B8<FEsJ3dS}aNOL8j!}=)ajRRk;d19XfFlL_VpRpi-$!%)-6zST{3*nnDu1P5LaRqBt>fQyO)$<w+&|"
        "5SxJ#DO0*dA4RQk@0`-+@1Um{?vop@{<W1wGm$%t-r9G~Yx3Z>ngJ;mqvw?gPX-X9r4W`I0)xtFFb$cxxQi8gwbLbVNcQ64ryF7Q=&N1L6MWuVH*T8fG}Bb5"
        "KLe2O48V>pg$WNELr(G+n-N`Ay?~7JhOY|C1mj;rl4n3!$cWG);Fu3c3nbf2EQZXL<&&{pZD$k?Vv0`Wr(BZZWDTxdlg?7UU*$?VG3OY#RX^qnGA7DXU$!oa"
        "EFC`O<G`bSROtgYUhz1jSi-_=9mqFfFh4%iVQF>p#r<@@_aGJ;LWoVol2PzYWuMCiiCgpQGa=>3PyTSW9prrcDu=7AF(g3S<v+6?m<l2b87Ku1-t_7B6*UG="
        "Ld9*7ygh)sff@Sd2>!bdaQ#8JkNQlKVj*3cOx6b9m(;+QmjKlKd-9vpTO{e`*W?{G7>jz(=>(^{jNdti`b7grDI2ovqX{=3yhL)u5Je^MRO-)@Lq>j$iQk><"
        "Yr&<=;A|`?UT=(=nGwS4j4Z@a@q?@hXVK9GM=Ca_b3RX$m&)CE>CNC}E2fn9!LQTsbFuOirKD+6a9})~5Y@Qsws<1*Ycs1+o@^i&Kf#%mfaAkiMsD+72G3P+"
        "vo!CN{@wjZ%hBG$yyx==cxb?9qwq7pI{p7{H0+I#0?L_vh9Qp$T#4lr2pxlp^_3MpWhYM}_cPy6Vvm!OZ+`LG77R03dZgQ1e)Jk_q5Xvr(S>6wEIDE`-5<JK"
        "1O!05{556TQj)I^Mo;?0a#t|tH6FtdZl>ZPG&#?<%o4MOd`BuGchOAOQfv{b<V<nxz@oEb0q2t7K4YfK9iNd%!v0hZ>DmBwY%H_V1hUcZ!M2lcrVsVq-ac4L"
        "Eo+sz*@ZoQIigzB4Id2>roy=A+{x<<I2*wRER;gjapx6$62?i(fv04d#3!e|cQ{O?7W-yWyh;xwW}Y7A_v^wA?V5yqM+GvB0aVw&k!zq?_t97&ynD*)4!40X"
        "n7)ECTHe8S0{qn|7V9*|jSW|0Erb;4>LIAUTAYW?Id{}exrNy3=W(HH9?iF#ClGD<f3<s-HYABkc75BuIfJ8bXXaF$X$;P<ZyOG8yH2H^puIY?dBtbBdiXy*"
        "6l*DnB2LU>z}2mZ<;ar+K)A)L(~5ILdb}OWq%tz}m0ne<9Z7n2KwL)2&F4(^iHh>+9;#Pt%Y<lI>1fd&)k5l<9=sM(hoH?OQ2vsq?-?*qa9FiB!BU%VkLQek"
        "sQJhKi+eo==GqBF)9KkLLl#R!0m2rh@Wyo=(;)oB>OsZcMOg(w9&q#|#^(Ko?tVkI+>tJ!3!>Es`Cl2<im3AJvGv3|Krok~dk?6D{6!0)MMuI)27GM{$PcBn"
        "?(f`@NSYHWH?@U%x53#n6Ab%HsXIL)y65N^U-Q=$Sz26JNWuGS5O6$A2qT?ZekyvOfBsvIny9MN;UgLbC9BdGAq=O8=lPpUOWwA>kD>+FRTVtH*HInyJE2zN"
        "0%wzE+DT^6yiV^(L`duolZ2mGuXmSSy*qvhf(bZu$-spe)%p0hOHIP$di5%CMC{;w*&LR+OT7dCw**3|c_n<~*R!2g1ymO7{Q95GXgG?24QJ(wRZUvXW2X&t"
        "Zm3~{(nMfpuY!QAb;smX%ZPLQsjMvbSU2tQdZ00jfVR>%q`+9DQ`~w#z14*Li1%r<_Q8l$<h=M?O%mnuly_^CA|X1x_ujd1a~h9hfFj-uauqoxd0DUUrmYnm"
        "ge^`zk%)vMJfUY)X@y%9Ao)m=O=-{<W^VP%OH(UOLMWsTdQS|gaRNVLFpl+a_nLiMx`4bvgsXUUk)wkxFn07358+H)sH<~CoT@F~m}t>Nh@2e}FM5<a(I8R)"
        "9`X3~jZBjMcd3UzlsdeF32sy}?7AZ(SQpubGKzoL4)2CPAv|qNy@!Wp9*d=}7gD`AYH;Y<Z`77(=97o*XW}3&*5U~+sX4JyN(Uu;{5eZo)+Ax01hYP^ji;>|"
        "9%zO??}CzU!{VKSysMYB7LvqXf0fH#@J6kCit-w@ytJh3XqQ}(9&e-c0000050ijivL&<H00GGk{v7}ScXY)#vBYQl0ssI200dcD"
    ),
    "src/orbit/visibility.py": (
        "{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;12x;kX--~Xb&7Kv{{VSpd+i(F;&ZgRMD}_ta(nYD|Oen;MX~Gcf)m4Srx54L}YEAxyDfbR%u5~QT^b8@`pHQnYrKC"
        "gBf8v$-<FL1kE!UbTd>=Sgjn0Z3=;5c18U5yRK1)21Luwv-MGtF+3xquIMwJkz#vVyek4OSid1AHH><DEVD$uK0TSCf00b@P*KU^l&~6Urksb0>9_<x@ZRA~"
        "43C_dXS|MM``?O<AW6ObdXu^^ukc02j={ox{2F)ZI@?<(esFjwAm`4HF^!`!H$P7XAt`B^7L<getT;c2b+4bV3LupzuFL@w68w83(Ua{+gfcuW7jOWtKLPvI"
        "^gX}g|3*fWE**Ve2v>Y1xMiCh=g_2cBnGol){yYzZMf^@0R;2=wwaOm@Yn~hSB<OAb_aW>zC+o<u7#_mD}bkk$z<~Dr?0{t`0+C3Jw_<y$GC?)^(*!DICllp"
        "Yl9rgOsrA6c9XihYYCvuTW2&Eu}C$ig!w}^MzYRbzmD~|0Pg!Wusfv*%7{)8-!FC(58!}sEA$LayEJhXdwIk^%e0v}hWH|^e`t0A%7;d|mN}t8K`ca7k03KP"
        "=jMa_*7=^h1Aze!2xn7)8iNCqV5t`=l;%4i%C&gT+dxT4i-|VFKef`A5^Jm@nKYUrZ&*q`xo4#}9hpWc#4il12+TbKPPyD%k**b1{F~=}Bo$XOdHjDyKRvG*"
        "HUU7k{!7k)=k1H*(`|eoK}}Y}ClIvIXg3KZXl=#f)w0E$AsO~Q(l@?(vj4F$s+EuMXC=;9{muimQPkehI>|eqv`=OAb}Xc66VdfsiRWh(R80B13})66>6W`k"
        "rpE;dV;dn-X>-wWUqfqBp_p;RGXJ5H4d;>$8j8wK?~{&LwC!<It{S#IKPlax_x)ku7sY0`^`1M0IhW+alAs#QFo-go$!mcx<Tdm=6~s^s;8V(#jy_u$`Os->"
        "U6mD+bg%gNn|I~O6#-DdLL%mRrobEoFyDHdiQ5Ix4xB&%J&5Uv(Pk)q@=lVGTs=Kwb(ufUKNl+IrfRfUXCMm3bs|w?&mFOVPJW{J+?FYykkN_z9A2&&pxpiW"
        "%t70|zFvuLT)F1SjoN>UUY4e6;6@b#2C{tasqJN2*V;J)0kZ%Q6^JY4b8suedX*zvSLKc%vp{Xh>ATsq_b#bg(m>%~<qqal*)F99u}M4TJMg5I)J!*130CJP"
        "ZL`L}y4j~4?|7;Hc~$!}ecd{z4GX8n9N>V>W0bo%6_EXbfblY-;J(GZUb$vmP7-h&gp*+eubZwMq(pS(avHp!iRe;LOZ|GlG=t~m{Jxx6!qw^$T2V;10!w99"
        "?TX{b+YmAa@L5hXg9=X$kSZm-mh9~Q8MzCNak)aZ54*6``ycYU;`?&gn;iMLUVD~ueX?qP@YyXAU8HlqH1iq-e2A@en+Q5nhLvdEF4gVQfk*7K=nLC&bWC;*"
        "v7zAiq_jrY#*ny~5}n?d1aPt@(`-a}W4KeTh{4N|6rETy_e^rm$>8qiuvw)P6!wNL)f_15ZrQQX^%E&1-FSVDNlcW)=_MN8<FjFFLgf(3dEg7H91!T+>u7ui"
        "^*H@f`A3Lei~EJq9B0U!a=k=zu;Vn+fL%@p==LGPN(%NETCR&NM=cycMYIaW=%r+&<5c2kJ<m$Jbag`ru4(!8Fg7Y-m)nABu8V(UEXp7!6?eU3)(1yYoRm!N"
        "p3kmKhRM2f=pz&<1-*S*tj|9;Wh~`#`rNN4FH=ijaCN2FiJ7y#+-AF7hAzRBY-@1<CfG2|+};1N8ATd09sK}l)3EX>Rh_>uas$5+M&k*b>r5r&1IuWx=aLcB"
        "-0B}gXGes#bARd<GCza9puRQAA)qIg#O$VB#nM=6H)Ip)N^QA6apMferJ}-9rL>$eB^a|KX->@o15o!PJm3Junds$-u!V<?7QNS&nw;Y^^k;_Yu7gQg?EeV?"
        "o;wQJ*WX8wG%(m*JweRVs+8g$6NVjhmSpB2sPOrkJ@34HQ%Ir9P=+Hc%8WY0d4Vd7z0fVJXX#PYe;COvkx5%swbYoK-q%VxPQ9q)=gwHf`wTe3AA(E>X5ISW"
        "*4%&U0hL-)%<gHNKEC-Tfy7XeVLdG@n3J`pzOveZ=n`I2StZgCy6A=bMVSfNt7bi5^rr0>&O}Y&o!bn_<p$LoqVVm_$7rJe<@SXDDmIBC^mCQt00FEG{v7}S"
        "PLNzDvBYQl0ssI200dcD"
    ),
}

EXPECTED_SHA12 = {
    "configs/e0_orbit.yaml": "bc004bf78042",
    "configs/e1_models.yaml": "630177a48e72",
    "configs/e2_algos.yaml": "6e74265252a9",
    "configs/e3_sched.yaml": "7c285d70068e",
    "configs/e4_noniid.yaml": "f1a462013dde",
    "configs/e5_controls.yaml": "074fa0f04de3",
    "configs/feat.yaml": "937450c92ce0",
    "data/tle/planet_20260917.json": "f4c232a5ec02",
    "data/tle/planet_20260917.txt": "fea7c513faa4",
    "scripts/run_features.py": "9c9106ac621b",
    "scripts/run_orbit.py": "fbfd201066e9",
    "src/__init__.py": "e3b0c44298fc",
    "src/compress/__init__.py": "e3b0c44298fc",
    "src/compress/codec.py": "65c10066bfa7",
    "src/compress/scheduler.py": "367a6143a5b5",
    "src/data/__init__.py": "e3b0c44298fc",
    "src/data/eurosat.py": "1a841ae8ec4b",
    "src/data/loader.py": "bdc9797ca56e",
    "src/data/partition.py": "fbadee5a8338",
    "src/eval/__init__.py": "e3b0c44298fc",
    "src/eval/stats.py": "342eea1f1acf",
    "src/fed/__init__.py": "e3b0c44298fc",
    "src/fed/algos.py": "96c48a8f5b5c",
    "src/fed/sim.py": "d4201512e663",
    "src/fed/train.py": "b91805704912",
    "src/manifest.py": "b36f3a58d512",
    "src/models/__init__.py": "e3b0c44298fc",
    "src/models/budget.py": "3b7150469207",
    "src/models/heads.py": "e84ba4a6bbea",
    "src/orbit/__init__.py": "e3b0c44298fc",
    "src/orbit/linkbudget.py": "aea220984636",
    "src/orbit/tle.py": "e46804850078",
    "src/orbit/visibility.py": "12f4e280855b",
}


def materialize():
    for rel, blob in FILES.items():
        p = REPO / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        text = lzma.decompress(base64.b85decode(blob)).decode('utf-8')
        got = hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]
        if got != EXPECTED_SHA12[rel]:
            raise SystemExit(f'sha không khớp cho {rel}: {got} != {EXPECTED_SHA12[rel]}')
        p.write_text(text, encoding='utf-8')
        print(f'[file] {rel:40s} sha12={got}')


LINKED = []


def link_inputs():
    """Output của notebook trước (kernelDataSources) -> repo/results/<x>. Không copy lại ra output."""
    for p in sorted(Path('/kaggle/input').glob('*/results/*')):
        dst = REPO / 'results' / p.name
        if p.is_dir() and not dst.exists():
            shutil.copytree(p, dst)
            LINKED.append(p.name)
            print(f'[in  ] {p} -> results/{p.name}')


def ensure_gpu():
    """P100 = sm_60; torch mặc định (cu12x) có thể không hỗ trợ -> thử matmul THẬT (paper #4)."""
    import torch
    if not torch.cuda.is_available():
        raise SystemExit('[gpu ] KHÔNG có GPU — dừng.')
    cap = torch.cuda.get_device_capability(0)
    print(f'[gpu ] {torch.cuda.get_device_name(0)} sm_{cap[0]}{cap[1]}, torch {torch.__version__}')
    try:
        a = torch.randn(64, 64, device='cuda'); _ = (a @ a).sum().item(); torch.cuda.synchronize()
        print('[gpu ] matmul thật: OK'); return
    except Exception as e:
        print(f'[gpu ] matmul thật: HỎNG ({type(e).__name__}) -> cài torch cu118')
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch==2.7.1', 'torchvision==0.22.1',
                        '--index-url', 'https://download.pytorch.org/whl/cu118'], capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        print('\n'.join(r.stderr.splitlines()[-15:])); raise SystemExit('[gpu ] cài torch cu118 thất bại')
    print('[gpu ] đã cài torch cu118 (process con sẽ dùng bản mới)')


def main():
    print('=' * 72); print(f'commit nguồn : {SOURCE_COMMIT}'); print(f'working tree : {"DIRTY" if SOURCE_DIRTY else "sạch"}'); print('=' * 72)
    materialize()
    link_inputs()
    if PIP:
        r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *PIP], capture_output=True, text=True, timeout=1200)
        print(f'[pip ] {PIP} rc={r.returncode}'); 
        if r.returncode != 0: print(r.stderr[-2000:]); raise SystemExit('[pip ] thất bại')
    if NEED_GPU:
        ensure_gpu()
    env = dict(os.environ, PYTHONPATH=str(REPO), TORCH_HOME='/kaggle/working/torchhub',
               SOURCE_COMMIT=SOURCE_COMMIT, SOURCE_DIRTY=str(SOURCE_DIRTY))
    if NEED_GPU:
        probe = ("import torch, torchvision; print(f'[env ] torch {torch.__version__} torchvision {torchvision.__version__}');"
                 "a=torch.randn(8,8,device='cuda'); (a@a).sum().item(); torch.cuda.synchronize(); print('[env ] matmul con: OK');"
                 "from torchvision.models import resnet18, ResNet18_Weights; m=resnet18(weights=ResNet18_Weights.IMAGENET1K_V1);"
                 "print(f'[env ] resnet18 IMAGENET1K_V1 loaded, {sum(p.numel() for p in m.parameters()):,} params')")
        subprocess.run([sys.executable, '-c', probe], env=env, check=True)
    cmd = [sys.executable, str(REPO / ENTRY), *ENTRY_ARGS]
    print(f'[run ] {" ".join(cmd[1:])}', flush=True)
    r = subprocess.run(cmd, cwd=str(REPO), env=env)
    src = REPO / 'results'
    if src.exists():
        dst = Path('/kaggle/working/results')
        if dst.exists(): shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if Path(d) == src and n in LINKED])
        for f in sorted(dst.rglob('*')):
            if f.is_file() and 'curves' not in f.parts: print(f'[out ] {f.relative_to(dst)}  {f.stat().st_size:,} B')
    shutil.rmtree(REPO, ignore_errors=True)  # không đẩy mã nguồn + input đã copy vào output
    raise SystemExit(r.returncode)


if __name__ == '__main__':
    main()
