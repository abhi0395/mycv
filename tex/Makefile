LATEX       = pdflatex
BASH        = bash -c
ECHO        = echo
RM          = rm -rf

TMP_SUFFS   = aux bbl blg log dvi ps eps out
RM_TMP      = ${RM} $(foreach suff, ${TMP_SUFFS}, *.${suff})

CHECK_RERUN = grep Rerun $*.log

ALL_FILES = cv.pdf pubs.pdf best_pubs.pdf cv_refs.pdf cv_full.pdf biosketch.pdf

all: ${ALL_FILES}

render-publications:
	cd .. && python scripts/render
	cd .. && python scripts/merge-sig-roles
	cd .. && python scripts/merge-first-roles
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_under_review.tex --roles tex/first_author_roles.tex --output tex/first_author_under_review_full.tex --allow-extra-roles
	cd .. && python scripts/merge-sig-roles --papers tex/first_author_refereed.tex --roles tex/first_author_roles.tex --output tex/first_author_refereed_full.tex --allow-extra-roles

${ALL_FILES} cv_without_pubs.pdf: render-publications

%.pdf: %.tex cvstyle.tex academic_cvstyle.tex pubs_ref.tex pubs_unref.tex ../data/pubs.json
	${LATEX} $<
	${LATEX} $<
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
cv_full.pdf: cv_full.tex cv.tex references.tex pubs_*.tex academic_cvstyle.tex ../data/pubs.json
	${LATEX} cv_full.tex
	${LATEX} cv_full.tex

clean:
	${RM_TMP} ${ALL_FILES}

.PHONY: all render-publications clean