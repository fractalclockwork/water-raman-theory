-- Pandoc filter: keep advisor-report.md GitHub-renderable and PDF-buildable.
--   ```math fences (GitHub display math)  -> display math
--   <!-- pagebreak --> (hidden on GitHub) -> \FloatBarrier\clearpage

function CodeBlock(el)
  if el.classes:includes("math") then
    return pandoc.Para({ pandoc.Math("DisplayMath", el.text) })
  end
end

function RawBlock(el)
  if el.format == "html" and el.text:match("^<!%-%-%s*pagebreak%s*%-%->$") then
    return pandoc.RawBlock("latex", "\\FloatBarrier\n\\clearpage")
  end
end
