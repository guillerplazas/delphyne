-- Gives every table explicit column widths.
--
-- pandoc writes a table of short rows to Word without widths, and
-- LibreOffice then lays its first column across the page and hides the
-- others. Here each column gets a share proportional to its longest
-- cell, and a narrow table stays narrow instead of filling the page.

local PAGE_CHARS = 100 -- characters that fit across the text width
local MIN_CHARS = 8 -- floor for a column, so short cells do not wrap

local function cell_length(cell)
  return pandoc.utils.stringify(pandoc.Div(cell)):len()
end

function Table(el)
  local longest = {}
  local function measure(row)
    for i, cell in ipairs(row) do
      longest[i] = math.max(longest[i] or MIN_CHARS, cell_length(cell) + 4)
    end
  end
  measure(el.headers)
  for _, row in ipairs(el.rows) do
    measure(row)
  end

  local total = 0
  for _, chars in ipairs(longest) do
    total = total + chars
  end
  local scale = 1 / math.max(total, PAGE_CHARS)
  local widths = {}
  for i, chars in ipairs(longest) do
    widths[i] = chars * scale
  end
  el.widths = widths
  return el
end
