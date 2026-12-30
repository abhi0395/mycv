# Abhijeet Anand's CV

[![Auto update](https://github.com/abhi0395/mycv/workflows/Auto%20update/badge.svg)](https://github.com/abhi0395/mycv/actions?query=workflow%3A%22Auto+update%22)

The structure of this CV is inspired by [Daniel Foreman-Mackey's CV template](https://github.com/dfm/cv), which I have heavily customized to suit my own taste and style. It is licensed under [Creative Commons Attribution 4.0](http://creativecommons.org/licenses/by/4.0/).

- [CV with publications](https://raw.githubusercontent.com/abhi0395/mycv/main-pdf/tex/cv_with_pubs.pdf)
- [CV without publications](https://raw.githubusercontent.com/abhi0395/mycv/main-pdf/tex/cv_without_pubs.pdf)
- [Publication list](https://raw.githubusercontent.com/abhi0395/mycv/main-pdf/tex/pubs.pdf)
- [Resume](https://raw.githubusercontent.com/abhi0395/mycv/main-pdf/tex/resume.pdf)

<hr>

$if(titleblock)$
$titleblock$

$endif$
$for(header-includes)$
$header-includes$

$endfor$
$for(include-before)$
$include-before$

$endfor$
$if(toc)$
$table-of-contents$

$endif$
$body$
$for(include-after)$

$include-after$
$endfor$
