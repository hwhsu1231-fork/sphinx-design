# Button i18n 修正摘要

```bash
conda create -p ./.conda --yes
conda activate ./.conda
conda install python=3.12 -c conda-forge --yes
export PYTHONNOUSERSITE=1
pip install .[rtd,testing]

pytest tests/test_misc.py -v
pytest tests/test_snippets.py -v

pytest tests/test_misc.py::test_buttons_with_gettext_translation -v
```

## 錯誤原因

### button-link：翻譯替換破壞連結節點

修正前，`button-link` 產生的節點結構如下：

```
paragraph (translatable=True，預設)   ← 被選為翻譯單位
  └─ reference (refuri="https://...")
       └─ Text("Button text")
```

Sphinx 的 `LocaleTransform` 在套用翻譯時，會把翻譯字串重新解析成新的 inline 節點，然後**整個替換**翻譯單位節點（`paragraph`）的所有子節點。結果 `reference` 節點連同 `refuri` 屬性一起被丟棄，按鈕文字出現了，但連結不見了。

### button-ref：gettext 無法抽取 msgid

`button-ref` 使用 `pending_xref` 節點，Sphinx 在 **reference resolution** 階段會將其轉換成真正的 `reference`。這個轉換過程中，子節點的 `source`/`line` 元資料會遺失。`MessageCatalogBuilder` 在走訪 doctree 提取翻譯訊息時，需要 `source`/`line` 才能建立 `msgid`；元資料遺失導致按鈕文字根本沒有被寫進 `.pot` 檔案，後續翻譯替換也就無從發生。

## 核心變更

- 在 `sphinx_design/shared.py` 新增 `create_translatable_inline()`，用來建立可被 gettext 抽出的 inline placeholder。這樣翻譯流程只會替換按鈕文字，不會破壞外層連結節點。
- 在 `sphinx_design/badges_buttons.py` 調整 button directive 的內容包裝方式：
	- 顯式文字內容改包進 translatable inline。
	- 外層 `paragraph` 標記為 `translatable=False`，避免整個 reference 容器被當成翻譯單位。
	- `button-ref` 額外在 `pending_xref` 外補上一個 translatable marker，解決 Sphinx 在 reference resolution 後導致 gettext 漏抓內容的問題。

## 行為修正

- `button-link` 的顯式內容現在可以被 gettext 正確抽取，且翻譯後仍保留外部連結。
- `button-ref` 的顯式內容現在可以被 gettext 正確抽取，且翻譯後仍保留內部連結。
- `ref-type: ref` 或 `ref-type: myst` 的內容不再因翻譯流程而遺失；例如 `**Bold text**` 這類內容也能進入 gettext catalog。

## 測試與回歸

- 在 `tests/test_misc.py` 新增 end-to-end 測試，驗證翻譯後的 button-link 與 button-ref HTML 仍有正確 `href` 與翻譯文字。
- 在 `tests/test_misc.py` 新增 gettext 回歸測試，直接驗證 `button-ref` 的顯式內容會寫進 `.pot`。
- 更新 `tests/test_snippets/snippet_pre_button-link.xml` 與 `tests/test_snippets/snippet_post_button-link.xml`，反映外層 `paragraph` 現在帶有 `translatable="False"`。

## 驗證結果

- 重新以 gettext builder 建構後，`build/gettext/badges_buttons.pot` 已包含以下條目：
	- `msgid "Button text"`
	- `msgid "Reference Button text"`
	- `msgid "**Bold text**"`
- 實際結果確認這次修正已涵蓋 button-link、button-ref，以及帶有 Markdown 標記的按鈕內容。

## 補充說明

- 工作樹中另外出現的 `.conda` 相關檔案屬於環境產物，並不是這次 button i18n 修正的一部分。
