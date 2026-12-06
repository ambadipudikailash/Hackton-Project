import io
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PIL import ImageDraw
from doorcheck.baseline import image_baseline
from doorcheck.dataset import generate,validate,degrade,read_rows
from doorcheck.evaluate import parse,score,request_model,run
from doorcheck.geometry import PALETTES,distance,grid,render
from doorcheck.report import write_report
from doorcheck.verify import verified_answer

class DoorCheck(unittest.TestCase):
    def test_known_path_and_sealed_door(self):
        edges={(0,1),(1,3),(2,3)}
        for doors,answer in [(edges,2),(edges-{(0,1)},"unreachable")]:
            im=render(2,2,doors,0,3,0)
            self.assertEqual(distance(doors,0,3),answer)
            self.assertEqual(verified_answer(im,2,2,0,3,answer),answer)
            self.assertEqual(image_baseline(im),answer)
            self.assertEqual(image_baseline(degrade(im)),answer)

    def test_wrong_answer_and_render_bug_are_rejected(self):
        im=render(2,2,{(0,1),(1,3)},0,3,0)
        with self.assertRaises(ValueError):
            verified_answer(im,2,2,0,3,"unreachable")
        x,y,s=grid(2,2)
        ImageDraw.Draw(im).line((x+s,y,x+s,y+s),fill=PALETTES[0][2],width=8)
        with self.assertRaises(ValueError):
            verified_answer(im,2,2,0,3,2)

    def test_scoring(self):
        for raw,expected,s in [("3",3,"correct"),("2",3,"wrong"),("  UNREACHABLE\n","unreachable","correct"),
                               ("three",3,"invalid"),("3 doors",3,"invalid"),("03",3,"invalid"),
                               ("```3```",3,"invalid"),("",3,"invalid")]:
            self.assertEqual(score(raw,expected)[0],s)
        with self.assertRaises(ValueError): parse(True)

    def test_api_images_and_blind_control_contract(self):
        with TemporaryDirectory() as tmp:
            im=Path(tmp)/"image.png"; im.write_bytes(b"sample")
            m={"url_env":"URL","key_env":"API_KEY","model_env":"MODEL"}
            e={"URL":"https://example.org/v1/chat/completions","API_KEY":"not-real","MODEL":"test-model"}
            for blind in (False,True):
                with patch.dict(os.environ,e), patch("doorcheck.evaluate.request.urlopen") as call:
                    fake=io.BytesIO(b'{"model":"model-version","choices":[{"message":{"content":"3"}}]}')
                    call.return_value=fake
                    self.assertEqual(request_model("Test question",im,m,blind)[:2],("3","model-version"))
                    req=call.call_args[0][0]; payload=json.loads(req.data)
                    self.assertEqual(set(payload),{"model","messages","temperature"})
                    contents=payload["messages"][0]["content"]
                    self.assertEqual(len(contents),1 if blind else 2)
                    self.assertNotIn("answer",str(payload))

    def test_repeatable_generation_and_end_to_end_report(self):
        with TemporaryDirectory() as td:
            parent=Path(td)
            cfg={"seed":7,"layouts":{"dev":3,"test":3,"shift":3},"stress":True}
            a,b=parent/"a",parent/"b"
            self.assertEqual(generate(a,cfg),generate(b,cfg))
            for name in ["questions.jsonl","answers.jsonl","scenes.jsonl","validation.json"]:
                self.assertEqual((a/name).read_bytes(),(b/name).read_bytes())
            self.assertEqual(run(a,parent/"preds.jsonl",["test"]),27)
            lines=read_rows(parent/"preds.jsonl")
            self.assertTrue(all(r["status"]=="correct" for r in lines if r["mode"]=="pixel"))
            write_report(parent/"preds.jsonl",a,parent/"report")
            self.assertIn("Offline controls only",(parent/"report"/"report.html").read_text())
            bad=read_rows(a/"questions.jsonl")[0]["image"]
            (a/bad).write_bytes(b"invalid image")
            with self.assertRaisesRegex(ValueError,"Image hash mismatch"):
                validate(a)

if __name__=="__main__": unittest.main()
