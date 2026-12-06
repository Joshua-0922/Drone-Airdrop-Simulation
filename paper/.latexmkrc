# latexmk        : build/main.pdf 한 번 컴파일
# latexmk -pvc   : 저장할 때마다 다시 컴파일하고 zathura 창을 갱신 (DISPLAY=:1 = VNC 데스크톱)
$pdf_mode = 1;
$out_dir = 'build';
$pdf_previewer = 'zathura %S';
@default_files = ('main.tex');
