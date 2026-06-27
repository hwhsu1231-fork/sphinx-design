from textwrap import dedent

from babel.messages import mofile, pofile
import pytest

from sphinx_design.icons import get_material_icon_data, get_octicon_data


def _write_message_catalog(path, content: str, locale: str = "zh_TW") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dedent(content).lstrip(), encoding="utf8")
    with path.open(encoding="utf8") as stream:
        catalog = pofile.read_po(stream, locale=locale)
    with path.with_suffix(".mo").open("wb") as stream:
        mofile.write_mo(stream, catalog)


def test_octicons(file_regression):
    """Test the available octicon names.

    This is intended to provide a diff of the octicons available,
    when the octicons are updated, to check if we are removing any
    (and hence breaking back-compatibility).
    """
    data = get_octicon_data()
    content = ""
    for octicon in sorted(data):
        content += f"{octicon}: {','.join(data[octicon]['heights'])}\n"
    file_regression.check(content)


@pytest.mark.parametrize("style", ["regular", "outlined", "round", "sharp", "twotone"])
def test_material(style, file_regression):
    """Test the available material icons names.

    This is intended to provide a diff of the octicons available,
    when the octicons are updated, to check if we are removing any
    (and hence breaking back-compatibility).
    """
    data = get_material_icon_data(style)
    content = ""
    for name in sorted(data):
        content += f"{name}: {','.join(data[name]['heights'])}\n"
    file_regression.check(content)


def test_tab_set_with_invalid_children(
    sphinx_builder, file_regression, normalize_doctree_xml
):
    """Test that tab-set with invalid children does not crash.

    This reproduces the issue from https://github.com/executablebooks/sphinx-design/issues/243
    where a ValueError was raised when a tab-set contained non-tab-item children.
    """
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"]})
    builder.src_path.joinpath("index.rst").write_text(
        """
Tab Test document
=================

.. tab-set::

   .. tab-item:: A

      A content

   foo

   .. tab-item:: B

      B content
""",
        encoding="utf8",
    )
    # Build should not crash, but should produce a warning
    builder.build(assert_pass=False)
    assert "All children of a 'tab-set' should be 'tab-item'" in builder.warnings

    # Valid tab items should still be processed
    doctree = builder.get_doctree("index", post_transforms=True)
    doctree.attributes.pop("translation_progress", None)
    file_regression.check(
        normalize_doctree_xml(doctree.pformat()),
        extension=".xml",
        encoding="utf8",
    )


def test_buttons_with_gettext_translation(sphinx_builder):
    """Test that translated button directives preserve their links and styling."""
    builder = sphinx_builder(
        conf_kwargs={
            "extensions": ["sphinx_design"],
            "language": "zh_TW",
            "locale_dirs": ["locale/"],
            "gettext_compact": False,
        }
    )
    builder.src_path.joinpath("index.rst").write_text(
        """
Buttons
=======

.. toctree::
    :hidden:

    target

.. button-link:: https://example.com
   :color: primary
   :shadow:

   Button link content

.. button-ref:: target
   :ref-type: doc
   :color: info

   Button ref content
""",
        encoding="utf8",
    )
    builder.src_path.joinpath("target.rst").write_text(
        """
Target
======
""",
        encoding="utf8",
    )
    _write_message_catalog(
        builder.src_path / "locale" / "zh_TW" / "LC_MESSAGES" / "index.po",
        """
        msgid ""
        msgstr ""
        "Project-Id-Version: sphinx-design tests\\n"
        "Language: zh_TW\\n"
        "MIME-Version: 1.0\\n"
        "Content-Type: text/plain; charset=UTF-8\\n"
        "Content-Transfer-Encoding: 8bit\\n"

        msgid "Button link content"
        msgstr "按鈕連結內容"

        msgid "Button ref content"
        msgstr "按鈕參考內容"
        """,
    )

    builder.build()

    result = builder.out_path.joinpath("index.html").read_text(encoding="utf8")
    assert 'class="sd-sphinx-override sd-btn sd-text-wrap sd-btn-primary sd-shadow-sm reference external"' in result
    assert 'href="https://example.com"' in result
    assert "按鈕連結內容" in result
    assert 'class="sd-sphinx-override sd-btn sd-text-wrap sd-btn-info reference internal"' in result
    assert 'href="target.html"' in result
    assert "按鈕參考內容" in result
    assert "Button link content" not in result
    assert "Button ref content" not in result


def test_button_ref_content_extracted_by_gettext(sphinx_builder):
    """Test that button-ref explicit text is extracted into gettext catalogs."""
    builder = sphinx_builder(
        buildername="gettext", conf_kwargs={"extensions": ["sphinx_design"]}
    )
    builder.src_path.joinpath("index.rst").write_text(
        """
Buttons
=======

.. button-ref:: index

   Reference Button text
""",
        encoding="utf8",
    )

    builder.build()

    pot = builder.out_path.joinpath("index.pot").read_text(encoding="utf8")
    assert 'msgid "Reference Button text"' in pot
