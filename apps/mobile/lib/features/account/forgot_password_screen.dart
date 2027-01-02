import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/stores.dart';
import 'login_view.dart';

/// 이메일로 인증번호를 받고, 그 번호로 새 비밀번호를 정한다.
class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key, required this.store});

  final AccountStore store;

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _code = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _sent = false;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    for (final field in [_email, _code, _password, _confirm]) {
      field.dispose();
    }
    super.dispose();
  }

  Future<void> _run(Future<String?> job, VoidCallback onDone) async {
    setState(() => _busy = true);
    final error = await job;
    if (!mounted) return;
    setState(() {
      _busy = false;
      _error = error;
    });
    if (error == null) onDone();
  }

  void _notify(String text) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));

  void _send() {
    if (_busy || !_form.currentState!.validate()) return;
    _run(widget.store.sendResetCode({'email': _email.text}), () => setState(() => _sent = true));
  }

  void _resend() => _run(
    widget.store.sendResetCode({'email': _email.text}),
    () => _notify('인증번호를 다시 요청했어요. 1분 안에 다시 요청했다면 먼저 받은 번호를 써 주세요.'),
  );

  void _reset() {
    if (_busy || !_form.currentState!.validate()) return;
    final body = {'email': _email.text, 'code': _code.text, 'password': _password.text};
    _run(widget.store.resetPassword(body), () {
      _notify('비밀번호를 바꿨어요. 새 비밀번호로 로그인해 주세요.');
      Navigator.pop(context);
    });
  }

  static final _codeRule = RegExp(r'^[0-9]{8}$');

  @override
  Widget build(BuildContext context) =>
      AuthPage(title: '비밀번호 찾기', formKey: _form, children: _sent ? _codeStep() : _emailStep());

  List<Widget> _emailStep() => [
    const KoText('가입할 때 쓴 이메일로 인증번호를 보내 드려요. 아이디도 함께 알려 드려요.', style: _guide),
    const SizedBox(height: 20),
    LabeledField(
      key: const ValueKey('email'),
      label: '이메일',
      controller: _email,
      autofill: AutofillHints.email,
      keyboard: TextInputType.emailAddress,
      maxLength: 254,
      validator: (value) => emailRule.hasMatch(value.trim()) ? null : '이메일 주소를 다시 확인해 주세요.',
      onSubmitted: _send,
    ),
    if (_error != null) FormError(_error!),
    FilledButton(onPressed: _busy ? null : _send, child: const Text('인증번호 받기')),
  ];

  List<Widget> _codeStep() => [
    KoText('${_email.text.trim()}로 가입한 계정이 있으면 인증번호가 도착해요. 10분 동안 쓸 수 있어요.', style: _guide),
    const SizedBox(height: 20),
    LabeledField(
      key: const ValueKey('code'),
      label: '인증번호',
      controller: _code,
      hint: '숫자 8자리',
      autofill: AutofillHints.oneTimeCode,
      keyboard: TextInputType.number,
      maxLength: 8,
      validator: (value) => _codeRule.hasMatch(value) ? null : '숫자 8자리를 입력해 주세요.',
    ),
    NewPasswordFields(label: '새 비밀번호', password: _password, confirm: _confirm, onSubmitted: _reset),
    if (_error != null) FormError(_error!),
    FilledButton(onPressed: _busy ? null : _reset, child: const Text('비밀번호 바꾸기')),
    const SizedBox(height: 12),
    Wrap(
      alignment: WrapAlignment.center,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        const Text('메일이 오지 않았나요?', style: noteStyle),
        TextButton(onPressed: _busy ? null : _resend, child: const Text('다시 받기')),
      ],
    ),
    Center(
      child: TextButton(
        onPressed: () => setState(() {
          _sent = false;
          _error = null;
        }),
        child: const Text('이메일 다시 입력'),
      ),
    ),
  ];

  static const _guide = TextStyle(fontSize: 16, height: 1.5);
}
