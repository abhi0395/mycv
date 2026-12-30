all:
	scripts/update-astro-pubs
	$(MAKE) readme
	python scripts/merge-sig-roles
	python scripts/merge-sig-roles --papers tex/first_author_under_review.tex --roles tex/first_author_roles.tex --output tex/first_author_under_review_full.tex --allow-extra-roles
	python scripts/merge-sig-roles --papers tex/first_author_refereed.tex --roles tex/first_author_roles.tex --output tex/first_author_refereed_full.tex --allow-extra-roles
	git --no-pager diff

readme:
	scripts/render
	cd tex && bash -o pipefail -c 'sed -E "s/\\\\input\\{(first_author_under_review|first_author_refereed|significant_author)_full\\}/\\\\input{\\1}/g" cv.tex | pandoc -s -f latex -o ../README.md --template=template.markdown --to=gfm --shift-heading-level-by=1'
	scripts/format-markdown

tex:
	cd tex && make

cv:
	@if [ "$(JOURNAL_METRICS)" = "1" ] || [ "$(IN_PREP)" = "1" ] || [ "$(REFERENCES)" = "1" ]; then \
		scripts/build-cv $(if $(filter 1,$(JOURNAL_METRICS)),--journal-metrics) $(if $(filter 1,$(IN_PREP)),--in-prep) $(if $(filter 1,$(REFERENCES)),--references); \
	else \
		scripts/compile; \
	fi

cv_without_pubs:
	$(MAKE) -C tex cv_without_pubs.pdf

ifneq ($(filter-out 1,$(JOURNAL_METRICS)),)
$(error JOURNAL_METRICS must be empty or 1)
endif
ifneq ($(filter-out 1,$(IN_PREP)),)
$(error IN_PREP must be empty or 1)
endif
ifneq ($(filter-out 1,$(REFERENCES)),)
$(error REFERENCES must be empty or 1)
endif

.PHONY: all readme tex cv cv_without_pubs
