LATEX       = pdflatex
BASH        = bash -c
ECHO        = echo
RM          = rm -rf

TMP_SUFFS   = aux bbl blg log dvi ps eps out
RM_TMP      = ${RM} $(foreach suff, ${TMP_SUFFS}, *.${suff})

CHECK_RERUN = grep Rerun $*.log
REFERENCES_DOCUMENT = \documentclass[letterpaper,11pt]{article}\input{academic_cvstyle}\hypersetup{pdftitle={Abhijeet Anand -- References}}\begin{document}\section*{References}\begin{cvitems}\input{references}\end{cvitems}\end{document}

ALL_FILES = cv_without_pubs.pdf cv_with_pubs.pdf pubs.pdf best_pubs.pdf

all: ${ALL_FILES}

render-publications:
	cd .. && python scripts/render
	cd .. && python scripts/merge-sig-roles
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_under_review.tex --roles tex/first_author_roles.tex --output tex/first_author_under_review_full.tex --allow-extra-roles
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_refereed.tex --roles tex/first_author_roles.tex --output tex/first_author_refereed_full.tex --allow-extra-roles

${ALL_FILES}: render-publications

%.pdf: %.tex academic_cvstyle.tex ../data/pubs.json
	${LATEX} $<
	${LATEX} $<
references.pdf: references.tex academic_cvstyle.tex
	${LATEX} -jobname=references '${REFERENCES_DOCUMENT}'
	${LATEX} -jobname=references '${REFERENCES_DOCUMENT}'
significant_author_full.tex: significant_author.tex significant_roles.tex
	cd .. && python scripts/merge-sig-roles
first_author_under_review_full.tex: first_author_under_review.tex first_author_roles.tex
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_under_review.tex --roles tex/first_author_roles.tex --output tex/first_author_under_review_full.tex --allow-extra-roles
first_author_refereed_full.tex: first_author_refereed.tex first_author_roles.tex
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_refereed.tex --roles tex/first_author_roles.tex --output tex/first_author_refereed_full.tex --allow-extra-roles
cv_with_pubs.pdf: cv_with_pubs.tex cv.tex pubs_*.tex academic_cvstyle.tex ../data/pubs.json
	${LATEX} cv_with_pubs.tex
	${LATEX} cv_with_pubs.tex

clean:
	${RM_TMP} ${ALL_FILES}

.PHONY: all render-publications clean