LATEX       = pdflatex
BASH        = bash -c
ECHO        = echo
RM          = rm -rf

TMP_SUFFS   = aux bbl blg log dvi ps eps out
RM_TMP      = ${RM} $(foreach suff, ${TMP_SUFFS}, *.${suff})

CHECK_RERUN = grep Rerun $*.log

ALL_FILES = cv.pdf pubs.pdf cv_pubs.pdf cv_refs.pdf cv_full.pdf biosketch.pdf

all: render-publications ${ALL_FILES}

render-publications:
	cd .. && python scripts/render

%.pdf: %.tex cvstyle.tex academic_cvstyle.tex pubs_ref.tex pubs_unref.tex ../data/pubs.json
	${LATEX} $<
	${LATEX} $<
cv_pubs.pdf: cv.tex pubs_*.tex academic_cvstyle.tex ../data/pubs.json
	${LATEX} -jobname=cv_pubs "\def\withpubs{}\input{cv}"
	${LATEX} -jobname=cv_pubs "\def\withpubs{}\input{cv}"
cv_refs.pdf: cv_refs.tex cv.tex references.tex academic_cvstyle.tex
	${LATEX} cv_refs.tex
	${LATEX} cv_refs.tex
significant_author_full.tex: significant_author.tex significant_roles.tex
	cd .. && python scripts/merge-sig-roles
first_author_full.tex: first_author.tex first_author_roles.tex
	cd .. && python scripts/merge-first-roles
first_author_under_review_full.tex: first_author_under_review.tex first_author_roles.tex
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_under_review.tex --roles tex/first_author_roles.tex --output tex/first_author_under_review_full.tex --allow-extra-roles
first_author_refereed_full.tex: first_author_refereed.tex first_author_roles.tex
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_refereed.tex --roles tex/first_author_roles.tex --output tex/first_author_refereed_full.tex --allow-extra-roles
cv_full.pdf: cv_full.tex cv.tex first_author_under_review_full.tex first_author_refereed_full.tex significant_author_full.tex references.tex pubs_*.tex academic_cvstyle.tex ../data/pubs.json
	${LATEX} cv_full.tex
	${LATEX} cv_full.tex

clean:
	${RM_TMP} ${ALL_FILES}

.PHONY: all render-publications clean