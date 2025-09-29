LANG_PACKAGES=(
"tesseract-langpack-chi-sim"
"tesseract-langpack-chi_sim"
"tesseract-data-chi_sim"
"tesseract-lang-chinese-simplified"
)

INSTALLED=false
for pkg in "${LANG_PACKAGES[@]}"; do
	echo "尝试安装: $pkg"
	if dnf install -y "$pkg" 2>/dev/null; then
		echo "✓ 通过包管理器安装中文语言包成功: $pkg"
		INSTALLED=true
		break
	fi
done
