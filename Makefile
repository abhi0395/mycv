all:
	scripts/update-astro-pubs
	scripts/render
	python scripts/merge-sig-roles
	python scripts/merge-first-roles
	python scripts/merge-sig-roles --papers tex/first_author_under_review.tex --roles tex/first_author_roles.tex --output tex/first_author_under_review_full.tex --allow-extra-roles
	python scripts/merge-sig-roles --papers tex/first_author_refereed.tex --roles tex/first_author_roles.tex --output tex/first_author_refereed_full.tex --allow-extra-roles
	cd tex && pandoc -s cv.tex -o ../README.md --template=template.markdown --to=gfm
	scripts/format-markdown
	git --no-pager diff

tex:
	cd tex && make

cv:
	@if [ "$(JOURNAL_METRICS)" = "1" ] || [ "$(IN_PREP)" = "1" ]; then \
		scripts/build-cv $(if $(filter 1,$(JOURNAL_METRICS)),--journal-metrics) $(if $(filter 1,$(IN_PREP)),--in-prep); \
	else \
		scripts/compile; \
	fi

ifneq ($(filter-out 1,$(JOURNAL_METRICS)),)
$(error JOURNAL_METRICS must be empty or 1)
endif
ifneq ($(filter-out 1,$(IN_PREP)),)
$(error IN_PREP must be empty or 1)
endif

.PHONY: all tex cv
