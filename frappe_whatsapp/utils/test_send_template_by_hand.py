"""Sending a numbered PDF template from a document's "Send To Whatsapp" menu."""

import json
import unittest
from unittest.mock import patch

import frappe

from frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_message import whatsapp_message as wm
from frappe_whatsapp.utils import flow_notifications as flow

HEADER = {"type": "header", "parameters": [{"type": "document", "document": {"link": "x", "filename": "PO-1.pdf"}}]}


class Msg:
	"""Just enough of a WhatsApp Message for send_template."""

	template = "po-en"
	to = "9000000000"
	reference_doctype = "Purchase Order"
	reference_name = "PO-1"
	body_param = attach = message = product_catalog_json = template_parameters = None

	def __init__(self):
		self.flags = frappe._dict()
		self.sent = None

	def notify(self, data):
		self.sent = data


def send(field_names, values):
	template = frappe._dict(
		name="po-en", actual_name="po", template_name="po", language_code="en", header_type="DOCUMENT",
		field_names=field_names, sample_values="a,b", template="{{1}} for {{2}}", buttons=[], sample=None,
	)
	msg = Msg()
	doc = frappe._dict(doctype="Purchase Order", name="PO-1")
	with patch.object(wm.frappe, "get_doc", side_effect=lambda dt, *a: template if dt == "WhatsApp Templates" else doc), \
		patch.object(wm, "format_number", side_effect=lambda n: n), \
		patch.object(flow, "template_value", side_effect=lambda d, f: values.get(f) or "-"), \
		patch.object(flow, "document_header", return_value=(HEADER, "PO-1.pdf")):
		wm.WhatsAppMessage.send_template(msg)
	return msg


class TestSendTemplateByHand(unittest.TestCase):
	def test_field_names_on_separate_lines_fill_each_variable(self):
		msg = send("name\nsupplier_name", {"name": "PO-1", "supplier_name": "Acme"})
		body = next(c for c in msg.sent["template"]["components"] if c["type"] == "body")
		self.assertEqual([p["text"] for p in body["parameters"]], ["PO-1", "Acme"])
		self.assertEqual(json.loads(msg.template_parameters), ["PO-1", "Acme"])

	def test_comma_separated_names_still_work_and_empty_values_are_a_dash(self):
		msg = send("name, supplier_name", {"name": "PO-1"})
		body = next(c for c in msg.sent["template"]["components"] if c["type"] == "body")
		self.assertEqual([p["text"] for p in body["parameters"]], ["PO-1", "-"])

	def test_a_document_header_carries_the_pdf(self):
		msg = send("name\nsupplier_name", {})
		self.assertIn(HEADER, msg.sent["template"]["components"])


if __name__ == "__main__":
	unittest.main()
