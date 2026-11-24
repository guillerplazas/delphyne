-- Keep the Markdown readable; use vector figures and shaded boxes in PDF.
function Strong(strong)
  if FORMAT:match("latex") then
    local inlines = {pandoc.RawInline("latex", "\\textcolor{briefemphasis}{\\textbf{")}
    for _, inline in ipairs(strong.content) do
      table.insert(inlines, inline)
    end
    table.insert(inlines, pandoc.RawInline("latex", "}}"))
    return inlines
  end
end

function Code(code)
  if FORMAT:match("latex") then
    -- Keep the Code node so Pandoc performs all escaping in its writer.
    return {pandoc.RawInline("latex", "\\briefcode{"), code,
            pandoc.RawInline("latex", "}")}
  end
end

function Image(image)
  if FORMAT:match("latex") then
    image.src = image.src:gsub("%.png$", ".pdf")
  end
  return image
end

function Div(div)
  if FORMAT:match("latex") and div.classes:includes("config") then
    local blocks = {pandoc.RawBlock("latex", "\\begin{configbox}")}
    for _, block in ipairs(div.content) do
      table.insert(blocks, block)
    end
    table.insert(blocks, pandoc.RawBlock("latex", "\\end{configbox}"))
    return blocks
  end
  if FORMAT:match("latex") and div.classes:includes("infobox") then
    local blocks = {pandoc.RawBlock("latex", "\\begin{briefbox}")}
    for _, block in ipairs(div.content) do
      table.insert(blocks, block)
    end
    table.insert(blocks, pandoc.RawBlock("latex", "\\end{briefbox}"))
    return blocks
  end
end
